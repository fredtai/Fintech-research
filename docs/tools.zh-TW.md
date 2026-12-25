# MCP 工具參考

所有工具透過本地 MCP 伺服器（`mcp-server/server.py`）暴露，由任意支援 MCP 的本機 Agent 透過 stdio 傳輸層呼叫。全部工具僅使用免費資料來源。

## 工具清單

| 工具 | 資料來源 | 免費依據 | 港股支援 | 頻率限制 | 快取 |
|------|----------|----------|----------|----------|------|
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
| `run_sql` | yfinance + SQLite | 開源 | 是 | 不適用 | — |
| `get_ticker_info` | yfinance | 公開數據 | 是 | 禮貌訪問 | 24h |
| `get_price_history` | yfinance | 公開數據 | 是 | 禮貌訪問 | 1h |
| `get_sec_filings` | SEC EDGAR | 免費官方 API | 否（僅美股） | 10 次/秒 | — |
| `get_hkex_disclosures` | HKEX 披露易 | 免費公開訪問 | 是 | 間隔 2 秒 | — |
| `get_macro_data` | FRED | 免費官方 API | 不適用 | 120 次/分鐘 | — |
| `get_news_signals` | NewsAPI + RSS | 免費額度 | 是 | 100 次/天（NewsAPI） | — |
| `fiscal_calendar` | 本地 JSON | 自行維護 | 是 | 不適用 | 靜態 |
| `batch_ticker_info` | yfinance | 公開數據 | 是 | 每次最多 10 檔 | 24h |
| `cross_check_financials` | SEC / Apple / Microsoft / Eastmoney vs Yahoo | Annual | — | — | — |
| `get_service_metrics` | MCP process | — | — | — | — |
| `get_ah_spread` | yfinance | 公開數據 | 是 | 每次最多 10 檔 | 1h |

## 工具詳情

### run_sql
唯讀查詢本機 SQLite 快取，最多回傳 20 列。
- **輸入**：SQL 查詢字串
- **輸出**：JSON 結果集
- **用途**：跨標的複雜篩選、歷史對比

### get_ticker_info
獲取標的靜態資訊（公司概況、產業、市值等）。
- **輸入**：標的代碼（如 `0700.HK`、`AAPL`）
- **輸出**：公司元資料 JSON
- **港股支援**：完整——所有 `.HK` 後綴均可透過 yfinance 解析

### get_price_history
獲取歷史 OHLCV 行情數據。
- **輸入**：標的代碼、週期（1d 至 max）、間隔（1d、1wk、1mo）
- **輸出**：價格記錄 JSON 陣列
- **港股支援**：完整——港股交易日與價格

### get_sec_filings
查詢 SEC EDGAR 美股申報文件。
- **輸入**：美股代碼、文件類型（10-K、10-Q、8-K）、數量
- **輸出**：申報文件元資料與連結 JSON 陣列
- **港股支援**：否——僅限美國證券

### get_hkex_disclosures
抓取 HKEX 披露易平台監管公告。
- **輸入**：港股代碼（如 `0700`）、類別（公告、申報文件）、數量
- **輸出**：公告標題、日期、文件連結 JSON 陣列
- **港股支援**：是——港股首要監管資料來源

### get_macro_data
從 FRED 獲取宏觀經濟時間序列。
- **輸入**：FRED 序列 ID（如 `DGS10` 為 10 年期美債利率、`DEXCHUS` 為 USD/CNY）
- **輸出**：日期-數值觀測 JSON 陣列
- **港股支援**：不適用——宏觀數據為國家級

### get_news_signals
聚合 NewsAPI 與 RSS 訂閱源的新聞頭條。
- **輸入**：查詢關鍵詞（標的或主題）、來源偏好、數量
- **輸出**：標題、來源、時間戳、情緒訊號的 JSON 陣列
- **港股支援**：是——NewsAPI 覆蓋全球英文新聞

### fiscal_calendar
查詢主要港股公司的財年截止日。
- **輸入** — `action="list"` / `action="get", ticker="9988.HK"` / `action="quarter_end", ticker="9988.HK", fiscal_year=2026, quarter=1`
- **輸出**：財年截止月份、財季映射 JSON
- **港股支援**：是——覆蓋 15+ 家主要港股公司

### batch_ticker_info
一次呼叫高效獲取多檔標的資訊。
- **輸入**：標的代碼陣列（最多 10 個）
- `{"results": [...], "count": n}`
- **港股支援**：是——支援美股 + 港股混合批量

### get_ah_spread
計算兩地上市公司的 A 股對 H 股溢價/折讓價差。
- `h_ticker="2318.HK"`
- 最近共同交易日的收盤價、每港元兌人民幣匯率及日期。 `spread_pct = (a_price_cny / (h_price * cny_per_hkd) - 1) * 100`
- **港股支援**：是——南向通資金流分析的核心功能

### cross_check_financials / get_service_metrics

核對已映射美股最新 10-K 總資產與股東權益，單位為美元。執行指標包括行程內快取命中率、資料來源耗時及累計錯誤數。

- `cross_check_financials("AAPL")` → `matched`, `mismatch`, `unavailable`
- `cross_check_financials("AAPL","apple",2025)` · Apple FY25 Q4 PDF, FY24/25
- `cross_check_financials("600519.SS","eastmoney",2024)` · CN vendor comparison · [Scope](sources-research.md)
- `get_service_metrics()` → `cache.<name>.hit_rate`, `api.<name>.mean_ms`, `api.<name>.p95_ms`, `api.<name>.errors_total`

## 規劃、三表與同業比較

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

[Data](data-sources.zh-TW.md) · [Index](README.md)
