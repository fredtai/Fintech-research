"""Small read-only probes. No keys, raw responses or exception messages in output."""

import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp-server"))
import yfinance as yf
import server
from statement_check import sec_balance, reconcile

rows = []


def probe(name, fetch, validate, enabled=True):
    started = time.perf_counter()
    status = "no-key"
    data = None
    if enabled:
        try:
            data = fetch()
            if isinstance(data, dict) and (data.get("mock") or data.get("error")):
                status = "invalid-response"
                if name == "SEC-filings" and data.get("error") == "SEC HTTP 403":
                    status = "HTTP-403"
            else:
                status = (
                    "ok"
                    if validate(data)
                    else (
                        "mismatch"
                        if isinstance(data, dict) and data.get("status") == "mismatch"
                        else "empty-or-invalid"
                    )
                )
        except Exception as exc:
            status = type(exc).__name__
            if getattr(exc, "response", None) is not None:
                status += f"-{exc.response.status_code}"
    rows.append(f"{name}={status} ({(time.perf_counter() - started) * 1000:.0f}ms)")
    return data if status == "ok" else None


probe(
    "Yahoo-OHLC",
    lambda: server.get_price_history("AAPL", "1mo"),
    lambda x: bool(x["data"]) and 0 < x["data"][-1]["close"] < math.inf,
)
sec = probe(
    "SEC-XBRL", lambda: sec_balance("AAPL"), lambda x: x["values"]["Assets"] > 0
)
company = yf.Ticker("AAPL")
annual = probe("Yahoo-annual", lambda: company.balance_sheet, lambda x: not x.empty)
if annual is not None:
    info = probe(
        "Yahoo-currency",
        lambda: company.info,
        lambda x: bool(x.get("financialCurrency")),
    )
    currency = info.get("financialCurrency") if info else None
    # Apple FY2024 Form 10-K, consolidated balance sheets in millions of USD.
    # https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm
    historical = {
        "date": "2024-09-28",
        "filed": "2024-11-01",
        "accession": "0000320193-24-000123",
        "values": {"Assets": 364980000000, "StockholdersEquity": 56950000000},
    }
    historical_frame = annual.loc[:, annual.columns.strftime("%Y-%m") == "2024-09"]
    probe(
        "AAPL-2024-10K",
        lambda: reconcile(historical, historical_frame, currency, "AAPL"),
        lambda x: x["status"] == "matched",
    )
if sec and annual is not None:
    result = probe(
        "AAPL-USD",
        lambda: reconcile(sec, annual, currency, "AAPL"),
        lambda x: x["status"] == "matched",
    )
    if result:
        rows.append(
            f"Assets+Equity={result['status']} {result['date']} {result['accession']}"
        )
probe(
    "SEC-filings",
    lambda: server.get_sec_filings("AAPL", ["10-K"], 1),
    lambda x: bool(x["filings"] and x["filings"][0]["url"]),
)
probe(
    "HKEX",
    lambda: server.get_hkex_disclosures("0700", limit=1),
    lambda x: bool(x["announcements"] and x["announcements"][0]["title"]),
)
probe(
    "RSS",
    lambda: server.get_news_signals("the", "rss", 1),
    lambda x: bool(x["articles"]),
)
probe(
    "FRED-api" if os.getenv("FRED_API_KEY") else "FRED-csv",
    lambda: server.get_macro_data("DGS10"),
    lambda x: bool(x["data"]),
)
probe(
    "NewsAPI",
    lambda: server.get_news_signals("Apple", limit=1),
    lambda x: bool(x["articles"]),
    bool(os.getenv("NEWS_API_KEY")),
)
for source in ("submissions", "yahoo"):
    probe(
        source + "-filings",
        lambda: server.get_sec_filings("AAPL", ["10-K", "10-Q", "8-K"], 3, source),
        lambda x: bool(x["filings"] and x["filings"][0]["url"]),
    )
probe(
    "Yahoo-RSS",
    lambda: server.get_news_signals("AAPL", "yahoo", 2),
    lambda x: bool(x["articles"]),
)
probe(
    "Yahoo-statements",
    lambda: server.get_annual_financials("AAPL"),
    lambda x: any({"revenue", "assets", "cfo"} <= set(r) for r in x["annual"]),
)


def auto_sample():
    import json
    from datetime import datetime, timezone

    result = server.benchmark_history("TSLA", "operating_margin", [2023, 2024, 2025])
    if result.get("series") and os.getenv("GITHUB_ACTIONS"):
        summary = {
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "commit": os.environ["GITHUB_SHA"],
            "metric": result["metric"],
            "mae_pp": result["walk_forward"]["mae_pp"],
            "baseline_mae_pp": result["walk_forward"]["baseline_mae_pp"],
            "source": result["source"],
            "scope": result["scope"],
            "sample": [r["ticker"] for r in result["universe"]["candidates"]],
            "statistics": [
                {
                    k: row[k]
                    for k in ("year", "n", "status", "median", "q1", "q3")
                    if k in row
                }
                for row in result["series"]
            ],
        }
        with open("cohort-summary.json", "w") as f:
            json.dump(summary, f, indent=2)
    if result.get("walk_forward", {}).get("mae_pp") is not None:
        w = result["walk_forward"]
        print(
            f"::notice::Auto margin MAE {w['mae_pp']:.3f} pp vs persistence {w['baseline_mae_pp']:.3f} pp"
        )
    return result


probe(
    "FY2023-25-auto",
    auto_sample,
    lambda x: len(x["series"]) == 3 and all(s["status"] == "ok" for s in x["series"]),
)
for symbol, provider, fy in [("AAPL", "apple", 2025), ("600519.SS", "eastmoney", 2024)]:
    probe(
        f"{symbol}-{provider}-{fy}",
        lambda: server.cross_check_financials(symbol, provider, fy),
        lambda x: x["status"] == "matched",
    )
for fy in (2024, 2025):
    probe(
        f"MSFT-issuer-{fy}",
        lambda: server.cross_check_financials("MSFT", "microsoft", fy),
        lambda x: x["status"] == "matched",
    )
probe(
    "MSFT-workflow",
    lambda: server.run_research("核对微软2025年财报", 2025),
    lambda x: x["complete"] and x["steps"]["verify"]["score"] > 0,
)
for row in reversed(rows):
    level = (
        "notice"
        if any(flag in row for flag in ("=ok ", "=no-key ", "=matched "))
        else "warning"
    )
    print(
        f"::{level}::"
        + row.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
    )
with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as summary:
    print("\n".join(f"- {row}" for row in rows), file=summary)
# A provider outage is distinct from conflicting statements. A partial run
# emits warnings even if the primary data and historical control both pass.
required = {"Yahoo-OHLC", "Yahoo-annual", "AAPL-2024-10K", "HKEX", "RSS"}
passed = {r.split("=")[0] for r in rows if "=ok " in r}
if any("=mismatch " in r for r in rows) or not required.issubset(passed):
    sys.exit(1)
