# MCP Tools Reference

[English](tools.md) · [简体中文](tools.zh-CN.md) · [繁體中文](tools.zh-TW.md)

All tools are exposed through the local MCP server (`mcp-server/server.py`) and are consumed by any MCP-capable local agent via stdio transport. Every tool uses free data sources only.

## Tool Inventory

| Tool | Data Source | Free Basis | HK Support | Rate Limit | Cache |
|------|-------------|------------|------------|------------|-------|
| `plan_research` | [Intent rules](../config/intents.json) | Local | ✓ | 3000 chars | — |
| `get_annual_financials` | Yahoo Finance | Single source | ✓ | 5 FY | — |
| `resolve_industry` | [Crosswalk](industries/catalog.md) | Local | ✓ | — | — |
| `run_research` | [Annual workflow](execution.md) | Mixed | Limited | 1 issuer | — |
| `compare_valuations` | [Paired tests](execution.md) | Local | ✓ | 100 rows | — |
| `statement_versions` | [Local SQLite](history.md) | Yahoo on refresh | ✓ | 100 versions | persistent |
| `valuation_backtest` | [Archived inputs](history.md) | Local | ✓ | 100 | — |
| `peer_universe` | [Issuer map](../config/securities.csv) | Local | ✓ | 44 listings | — |
| `benchmark_history` | Yahoo Finance | Annual | US / CN auto | 5 FY | — |
| `industry_benchmark` | [Peer inputs](industries/README.md) | Local | ✓ | 200 | — |
| `industry_valuation` | [Models](industries/README.md) | Local | ✓ | — | — |
| `run_sql` | yfinance + SQLite | Open source | Yes | N/A | — |
| `get_ticker_info` | yfinance | Public data | Yes | Respectful | 24h |
| `get_price_history` | yfinance | Public data | Yes | Respectful | 1h |
| `get_sec_filings` | SEC EDGAR | Free official API | No (US only) | 10 req/s | — |
| `get_hkex_disclosures` | HKEX News | Free public access | Yes | 2s delay | — |
| `get_macro_data` | FRED | Free official API | N/A | 120 req/min | — |
| `get_news_signals` | NewsAPI + RSS | Free tier | Yes | 100/day (NewsAPI) | — |
| `fiscal_calendar` | Local JSON | Self-maintained | Yes | N/A | Static |
| `batch_ticker_info` | yfinance | Public data | Yes | Max 10/tick | 24h |
| `cross_check_financials` | SEC / Apple / Microsoft / Eastmoney vs Yahoo | Annual | — | — | — |
| `get_service_metrics` | MCP process | — | — | — | — |
| `get_ah_spread` | yfinance | Public data | Yes | Max 10/tick | 1h |

## Tool Details

### run_sql
Read the SQLite cache with a read-only query (up to 20 rows).
- **Input**: SQL query string
- **Output**: JSON result set
- **Use case**: Complex cross-ticker screening, historical comparisons

### get_ticker_info
Retrieve static ticker information (company profile, sector, market cap, etc.).
- **Input**: Ticker symbol (e.g., `0700.HK`, `AAPL`)
- **Output**: JSON with company metadata
- **HK Support**: Full — all `.HK` suffixes resolve via yfinance

### get_price_history
Retrieve historical OHLCV price data.
- **Input**: Ticker symbol, period (1d to max), interval (1d, 1wk, 1mo)
- **Output**: JSON array of price records
- **HK Support**: Full — HKEX trading days and prices

### get_sec_filings
Query SEC EDGAR for US company filings.
- **Input**: US ticker symbol, filing type (10-K, 10-Q, 8-K), count
- **Output**: JSON array of filing metadata and links
- **HK Support**: No — US securities only

### get_hkex_disclosures
Scrape HKEX News platform for regulatory announcements.
- **Input**: HK stock code (e.g., `0700`), category (announcements, filings), count
- **Output**: JSON array of disclosure titles, dates, and document links
- **HK Support**: Yes — primary HK regulatory data source

### get_macro_data
Fetch macroeconomic time series from FRED.
- **Input**: FRED series ID (e.g., `DGS10` for 10Y Treasury, `DEXCHUS` for USD/CNY)
- **Output**: JSON array of date-value observations
- **HK Support**: N/A — macro data is country-level

### get_news_signals
Aggregate news headlines from NewsAPI and RSS feeds.
- **Input**: Query keywords (ticker or topic), source preference, count
- **Output**: JSON array of headline, source, timestamp, sentiment signal
- **HK Support**: Yes — NewsAPI covers global English-language news

### fiscal_calendar
Look up fiscal year-end dates for major HK-listed companies.
- **Input** — `action="list"` / `action="get", ticker="9988.HK"` / `action="quarter_end", ticker="9988.HK", fiscal_year=2026, quarter=1`
- **Output**: JSON with fiscal year-end month, fiscal quarter mapping
- **HK Support**: Yes — covers 15+ major HK-listed companies

### batch_ticker_info
Efficiently retrieve info for multiple tickers in one call.
- **Input**: Array of ticker symbols (max 10)
- `{"results": [...], "count": n}`
- **HK Support**: Yes — mixed US + HK batches supported

### get_ah_spread
Calculate A-share vs H-share premium/discount spread for dual-listed companies.
- `h_ticker="2318.HK"`
- Latest common daily closes, CNY per HKD and date. `spread_pct = (a_price_cny / (h_price * cny_per_hkd) - 1) * 100`
- **HK Support**: Yes — core HK feature for connect-flow analysis

### cross_check_financials / get_service_metrics

Latest mapped US 10-K assets and equity in USD against Yahoo. Process-local cache hit rates, provider timing and cumulative errors.

- `cross_check_financials("AAPL")` → `matched`, `mismatch`, `unavailable`
- `cross_check_financials("AAPL","apple",2025)` · Apple FY25 Q4 PDF, FY24/25
- `cross_check_financials("600519.SS","eastmoney",2024)` · CN vendor comparison · [Scope](sources-research.md)
- `get_service_metrics()` → `cache.<name>.hit_rate`, `api.<name>.mean_ms`, `api.<name>.p95_ms`, `api.<name>.errors_total`

## Planner, financial statements and peer analysis

- `plan_research(query, context)` → [context, tasks, after, clarify](architecture.md)
- `get_annual_financials("AAPL")` → currency, annual, verification=single_source
- `resolve_industry("HK", "HSICS", "銀行")` → bank
- `peer_universe("600036.SH", ["CN","HK","US"])` · A/H issuer deduplication
- `benchmark_history("TSLA","operating_margin",[2023,2024,2025])` · retrospective US / CN auto groups
- `industry_benchmark(target, peers, ["nim"])` → [inputs and output](industries/README.md)
- `industry_valuation("bank", {"roe":0.14, "growth":0.02, "cost_of_equity":0.10, "book_per_share":10})` → 15
- `get_sec_filings("AAPL", ["10-K"], source="yahoo")` · edgar / submissions / yahoo
- `get_macro_data("DGS10")` · FRED API / FRED CSV
- `get_news_signals("AAPL", source="yahoo")` · newsapi / rss / yahoo

[Data](data-sources.md) · [Index](README.md)
