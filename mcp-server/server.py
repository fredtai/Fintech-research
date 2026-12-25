#!/usr/bin/env python3
"""
Fintech Research MCP Server
100% free, self-hosted. Consolidates institutional-grade data into a single local MCP.
Data: yfinance (HK+US), HKEX, FRED, NewsAPI, RSS, SEC EDGAR.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)
sys.path.insert(1, str(Path(DIR).parent))

from scripts.planner import plan
from scripts.workflow import compare_models, execute
from scripts.universe import universe, history
from scripts.industry import benchmark, sector_value, resolve

import supplements
import reported
from scripts.evidence import versions, backtest, walk_forward
from metrics import measure, snapshot
from statement_check import check_statement
from data_cache import Cache
from data_sources import UnifiedDataSource
from hkex_scraper import search_disclosures
from fred_client import get_series as fred_get_series
from news_client import get_news
from sec_client import search_filings
from fiscal_utils import fiscal_calendar_tool

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("ERROR: mcp package not installed. Install compatible dependencies with pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)

mcp = FastMCP("fintech-equity-data")
cache = Cache(db_path=os.path.join(DIR, "cache.db"))
ds = UnifiedDataSource(cache)
_batch_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="quote")

# ---------------------------------------------------------------------------
# Input validation (zero-trust: never trust caller-supplied params)
# ---------------------------------------------------------------------------
import re

_TICKER_RE = re.compile(r"^[A-Za-z0-9.\-]{1,20}$")
_STOCK_CODE_RE = re.compile(r"^\d{1,6}$")
_ALLOWED_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}
_ALLOWED_INTERVALS = {"1d", "5d", "1wk", "1mo", "3mo"}
_ALLOWED_SOURCES = {"newsapi", "rss", "yahoo"}
_READONLY_SQL = re.compile(r"^\s*(select|with|explain|pragma)\b", re.IGNORECASE)
_FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|vacuum|reindex)\b",
    re.IGNORECASE,
)


def _valid_ticker(t: str) -> bool:
    return isinstance(t, str) and bool(_TICKER_RE.match(t))


def _valid_stock_code(s: str) -> bool:
    return isinstance(s, str) and bool(_STOCK_CODE_RE.match(s))


def _clamp_limit(limit, lo=1, hi=50):
    try:
        return max(lo, min(hi, int(limit)))
    except (TypeError, ValueError):
        return lo


@mcp.tool()
def run_sql(query: str, params: list = None) -> dict:
    """Execute read-only SQL against cached data. Max 20 rows returned."""
    import sqlite3

    if not isinstance(query, str) or not query.strip():
        return {"error": "query must be a non-empty string", "rows": [], "row_count": 0}
    if _FORBIDDEN_SQL.search(query):
        return {"error": "write statements are not allowed (read-only tool)", "rows": [], "row_count": 0}
    if not _READONLY_SQL.match(query):
        return {"error": "only SELECT/WITH/EXPLAIN/PRAGMA statements allowed", "rows": [], "row_count": 0}
    if ";" in query.strip().rstrip(";"):
        return {"error": "multiple statements not allowed", "rows": [], "row_count": 0}
    try:
        uri = (Path(DIR) / "cache.db").resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            conn.execute("PRAGMA query_only=ON")
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params or [])
            columns = [d[0] for d in cursor.description or ()]
            rows = [dict(row) for row in cursor.fetchmany(20)]
            return {"columns": columns, "rows": rows, "row_count": len(rows)}
    except Exception as e:
        return {"error": str(e), "rows": [], "row_count": 0}


@mcp.tool()
def get_ticker_info(ticker: str) -> dict:
    """Get company fundamentals for a ticker. Supports .HK for HK equities."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    return ds.get_ticker_info(ticker)


@mcp.tool()
def get_price_history(ticker: str, period: str = "1y", interval: str = "1d") -> dict:
    """Get OHLCV price history. Max 100 rows for token efficiency."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    if period not in _ALLOWED_PERIODS:
        return {"error": f"period must be one of {sorted(_ALLOWED_PERIODS)}"}
    if interval not in _ALLOWED_INTERVALS:
        return {"error": f"interval must be one of {sorted(_ALLOWED_INTERVALS)}"}
    return ds.get_price_history(ticker, period, interval)


@mcp.tool()
def get_sec_filings(ticker: str, form_types: list = None, limit: int = 5, source: str = "edgar") -> dict:
    """Search SEC EDGAR filings. US equities only."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    if source in ("yahoo", "submissions"):
        return measure(source+"_filings", supplements.filings, ticker, form_types, _clamp_limit(limit), source)
    if source != "edgar":
        return {"error": "Expected edgar, submissions or yahoo"}
    return measure("search_filings", search_filings, ticker, form_types, _clamp_limit(limit))


@mcp.tool()
def get_hkex_disclosures(
    stock_code: str, category: str = "announcements", since: str = None, limit: int = 5
) -> dict:
    """Search HKEX disclosure announcements. Free public access."""
    if not _valid_stock_code(stock_code):
        return {"error": "stock_code must be 1-6 digits, e.g. '0700'"}
    return measure("search_disclosures", search_disclosures, stock_code, category, since, _clamp_limit(limit))


@mcp.tool()
def get_macro_data(series_id: str, start_date: str = None) -> dict:
    """Get FRED macroeconomic data. Free official API."""
    if not isinstance(series_id, str) or not re.match(r"^[A-Z0-9_]{2,30}$", series_id):
        return {"error": "invalid FRED series id format"}
    return measure("fred_get_series", fred_get_series, series_id, start_date)


@mcp.tool()
def get_news_signals(query: str, source: str = "newsapi", limit: int = 5) -> dict:
    """Get news with sentiment analysis. Free tier."""
    if not isinstance(query, str) or not (1 <= len(query) <= 200):
        return {"error": "query must be a string of 1-200 chars"}
    if source not in _ALLOWED_SOURCES:
        return {"error": f"source must be one of {sorted(_ALLOWED_SOURCES)}"}
    return measure("get_news", get_news, query, source, _clamp_limit(limit))


@mcp.tool()
def fiscal_calendar(
    action: str, ticker: str = None, fiscal_year: int = None, quarter: int = None
) -> dict:
    """List calendars (list), look up a ticker (get/fiscal_year), or request quarter_end with fiscal_year and quarter."""
    if ticker is not None and not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    if fiscal_year is not None and not (2000 <= int(fiscal_year) <= 2100):
        return {"error": "fiscal_year out of range"}
    if quarter is not None and quarter not in (1, 2, 3, 4):
        return {"error": "quarter must be 1-4"}
    return fiscal_calendar_tool(action, ticker, fiscal_year, quarter)


@mcp.tool()
def batch_ticker_info(tickers: list) -> dict:
    """Batch query up to 10 tickers. Token-optimized."""
    if not isinstance(tickers, list) or not tickers:
        return {"error": "tickers must be a non-empty list"}
    clean = [t for t in tickers[:10] if _valid_ticker(t)]
    if not clean:
        return {"error": "no valid tickers provided"}
    futures = {t: _batch_pool.submit(ds.get_ticker_info, t) for t in dict.fromkeys(clean)}
    by_ticker = {}
    for ticker, future in futures.items():
        try:
            by_ticker[ticker] = future.result()
        except Exception:
            by_ticker[ticker] = {"ticker": ticker, "error": "Quote unavailable"}
    results = [by_ticker[t] for t in clean]
    return {"results": results, "count": len(results)}


@mcp.tool()
def get_ah_spread(h_ticker: str) -> dict:
    """Calculate A-H share premium/discount. Requires .HK ticker."""
    if not _valid_ticker(h_ticker):
        return {"error": "invalid ticker format"}
    return ds.get_ah_spread(h_ticker)


@mcp.tool()
def get_service_metrics() -> dict:
    """Process cache hit rates, cumulative errors and latest 256 adapter latencies in ms."""
    return snapshot()


@mcp.tool()
def cross_check_financials(ticker: str, source: str = 'sec', year: int | None = None) -> dict:
    """Check Yahoo against latest SEC (no year), microsoft (MSFT FY2024/25), apple (AAPL FY2024/25) or eastmoney (CN FY, specify year)."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    if source != "sec":
        return measure("annual_control", reported.check, ticker.upper().replace(".SH", ".SS"), source, year)
    if year is not None:
        return {"status":"unavailable", "error":"SEC check covers latest filing only"}
    return measure("financials", check_statement, ticker.upper())


@mcp.tool()
def get_annual_financials(ticker: str) -> dict:
    """Yahoo annual financial statements, single source, unverified by SEC."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    return measure("annual_financials", supplements.financials, ticker)


@mcp.tool()
def statement_versions(ticker: str, refresh: bool=False, as_of: str | None=None) -> dict:
    """Read latest 100 local annual observations. Explicit refresh archives Yahoo changes, not confirmed restatements."""
    if not _valid_ticker(ticker) or (refresh and as_of is not None):
        return {"error":"Invalid ticker or historical refresh"}
    ticker=ticker.upper().replace(".SH",".SS")
    try:
        return versions(Path(DIR)/"statements.db",ticker,get_annual_financials(ticker) if refresh else None,as_of)
    except (ValueError,KeyError,TypeError):
        return {"error":"Invalid annual observation"}

@mcp.tool()
def run_research(query: str, year: int, inputs: dict | None=None) -> dict:
    """Execute one annual workflow. Review blocked, review and host_required tasks before proceeding."""
    try:
        return execute(query,year,inputs,cross_check_financials,get_annual_financials)
    except (TypeError,KeyError,ValueError,AttributeError,OverflowError) as exc:
        return {"error":str(exc)}

@mcp.tool()
def compare_valuations(industry: str, rows: list[dict]) -> dict:
    """Compare DDM and justified P/B with paired assumptions and the same outcome dates."""
    try:
        return compare_models(industry,rows)
    except (TypeError,KeyError,ValueError,AttributeError,OverflowError):
        return {"error":"Check paired financial-sector assumptions and outcomes"}

@mcp.tool()
def valuation_backtest(industry: str, rows: list[dict]) -> dict:
    """Score archived model inputs against later per-share prices. See docs/history.md for row format."""
    try:
        return backtest(industry,rows)
    except (KeyError,ValueError,TypeError,AttributeError,OverflowError):
        return {"error":"Check dates, supported model, numeric assumptions and provenance"}

@mcp.tool()
def plan_research(query: str, context: dict = None) -> dict:
    """Parse tasks, dependencies, instruments and terms. Pass previous result.context for follow-ups."""
    try:
        return plan(query, context)
    except ValueError as exc:
        return {"error": str(exc)}


@mcp.tool()
def resolve_industry(market: str, standard: str, code: str) -> dict:
    """Map a local classification to a candidate group, metric set and model. Confirm broad codes."""
    try:
        return resolve(market,standard,code)
    except ValueError as exc:
        return {"error":str(exc)}


@mcp.tool()
def peer_universe(ticker: str, markets: list[str] | None = None) -> dict:
    """Find domestic or cross-market peer candidates, grouping A/H shares by issuer. Confirm segments."""
    try:
        return universe(ticker, markets)
    except ValueError as exc:
        return {"error": str(exc)}


@mcp.tool()
def benchmark_history(ticker: str, metric: str, years: list[int]) -> dict:
    """Retrospective single-source FY metrics for the current US or CN auto sample, up to five years."""
    try:
        result=measure("benchmark_history",history,ticker,metric,years,get_annual_financials)
        result["walk_forward"]=walk_forward(result["series"])
        return result
    except ValueError as exc:
        return {"error": str(exc)}


@mcp.tool()
def industry_benchmark(target: dict, peers: list, metrics: list = None) -> dict:
    """Compare a normalized annual issuer record to other issuers. See docs/industries/README.md."""
    if len(peers)>200:
        return {"error":"Limit 200 peers"}
    try:
        return benchmark(target,peers,metrics)
    except (TypeError,ValueError) as exc:
        return {"error":str(exc)}


@mcp.tool()
def industry_valuation(industry: str, inputs: dict) -> dict:
    """Use sector-appropriate P/B, P/AFFO or EV/EBITDA and explicit assumptions."""
    try:
        return sector_value(industry,inputs)
    except ValueError as exc:
        return {"error":str(exc)}


if __name__ == "__main__":
    mcp.run(transport="stdio")
