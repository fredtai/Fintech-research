# MCP 工具参考

所有工具通过本地 MCP 服务器（`mcp-server/server.py`）暴露，由任意支持 MCP 的本地 Agent 通过 stdio 传输层调用。全部工具仅使用免费数据源。

## 工具清单

| 工具 | 数据源 | 免费依据 | 港股支持 | 频率限制 | 缓存 |
|------|--------|----------|----------|----------|------|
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
| `run_sql` | yfinance + SQLite | 开源 | 是 | 不适用 | — |
| `get_ticker_info` | yfinance | 公开数据 | 是 | 礼貌访问 | 24h |
| `get_price_history` | yfinance | 公开数据 | 是 | 礼貌访问 | 1h |
| `get_sec_filings` | SEC EDGAR | 免费官方 API | 否（仅美股） | 10 次/秒 | — |
| `get_hkex_disclosures` | HKEX 披露易 | 免费公开访问 | 是 | 间隔 2 秒 | — |
| `get_macro_data` | FRED | 免费官方 API | 不适用 | 120 次/分钟 | — |
| `get_news_signals` | NewsAPI + RSS | 免费额度 | 是 | 100 次/天（NewsAPI） | — |
| `fiscal_calendar` | 本地 JSON | 自行维护 | 是 | 不适用 | 静态 |
| `batch_ticker_info` | yfinance | 公开数据 | 是 | 每次最多 10 只 | 24h |
| `cross_check_financials` | SEC / Apple / Microsoft / Eastmoney vs Yahoo | Annual | — | — | — |
| `get_service_metrics` | MCP process | — | — | — | — |
| `get_ah_spread` | yfinance | 公开数据 | 是 | 每次最多 10 只 | 1h |

## 工具详情

### run_sql
只读查询本地 SQLite 缓存，最多返回 20 行。
- **输入**：SQL 查询字符串
- **输出**：JSON 结果集
- **用途**：跨标的复杂筛选、历史对比

### get_ticker_info
获取标的静态信息（公司概况、行业、市值等）。
- **输入**：标的代码（如 `0700.HK`、`AAPL`）
- **输出**：公司元数据 JSON
- **港股支持**：完整——所有 `.HK` 后缀均可通过 yfinance 解析

### get_price_history
获取历史 OHLCV 行情数据。
- **输入**：标的代码、周期（1d 至 max）、间隔（1d、1wk、1mo）
- **输出**：价格记录 JSON 数组
- **港股支持**：完整——港股交易日与价格

### get_sec_filings
查询 SEC EDGAR 美股申报文件。
- **输入**：美股代码、文件类型（10-K、10-Q、8-K）、数量
- **输出**：申报文件元数据与链接 JSON 数组
- **港股支持**：否——仅限美国证券

### get_hkex_disclosures
抓取 HKEX 披露易平台监管公告。
- **输入**：港股代码（如 `0700`）、类别（公告、申报文件）、数量
- **输出**：公告标题、日期、文件链接 JSON 数组
- **港股支持**：是——港股首要监管数据源

### get_macro_data
从 FRED 获取宏观经济时间序列。
- **输入**：FRED 序列 ID（如 `DGS10` 为 10 年期美债利率、`DEXCHUS` 为 USD/CNY）
- **输出**：日期-数值观测 JSON 数组
- **港股支持**：不适用——宏观数据为国家级

### get_news_signals
聚合 NewsAPI 与 RSS 订阅源的新闻头条。
- **输入**：查询关键词（标的或主题）、来源偏好、数量
- **输出**：标题、来源、时间戳、情绪信号的 JSON 数组
- **港股支持**：是——NewsAPI 覆盖全球英文新闻

### fiscal_calendar
查询主要港股公司的财年截止日。
- **输入** — `action="list"` / `action="get", ticker="9988.HK"` / `action="quarter_end", ticker="9988.HK", fiscal_year=2026, quarter=1`
- **输出**：财年截止月份、财季映射 JSON
- **港股支持**：是——覆盖 15+ 家主要港股公司

### batch_ticker_info
一次调用高效获取多只标的信息。
- **输入**：标的代码数组（最多 10 个）
- `{"results": [...], "count": n}`
- **港股支持**：是——支持美股 + 港股混合批量

### get_ah_spread
计算两地上市公司的 A 股对 H 股溢价/折让价差。
- `h_ticker="2318.HK"`
- 最近共同交易日的收盘价、人民币兑每港元汇率及日期。 `spread_pct = (a_price_cny / (h_price * cny_per_hkd) - 1) * 100`
- **港股支持**：是——南向通资金流分析的核心功能

### cross_check_financials / get_service_metrics

核对已映射美股最新 10-K 总资产与股东权益，单位为美元。运行指标包括进程内缓存命中率、数据源耗时及累计错误数。

- `cross_check_financials("AAPL")` → `matched`, `mismatch`, `unavailable`
- `cross_check_financials("AAPL","apple",2025)` · Apple FY25 Q4 PDF, FY24/25
- `cross_check_financials("600519.SS","eastmoney",2024)` · CN vendor comparison · [Scope](sources-research.md)
- `get_service_metrics()` → `cache.<name>.hit_rate`, `api.<name>.mean_ms`, `api.<name>.p95_ms`, `api.<name>.errors_total`

## 规划、三表与同行比较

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

[Data](data-sources.zh-CN.md) · [Index](README.md)
