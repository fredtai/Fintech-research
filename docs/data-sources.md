# Data sources

Official filings take priority for reported facts. Provider data supplies prices and normalized statements. News provides context. Each source has its own access and redistribution conditions.

| Research need | Preferred path | Alternative or limitation |
|---|---|---|
| US disclosure | SEC EDGAR | SEC Submissions or Yahoo filing index. A link alone does not verify a filing |
| Annual financials | SEC facts vs Yahoo | Single-source Yahoo statements retain currency and reporting dates |
| Hong Kong announcements | HKEXnews | Verify issuer and date against the linked document |
| Macro | FRED API with key | Public FRED graph CSV without key |
| News | NewsAPI with key | General RSS or ticker-specific Yahoo Finance RSS |
| Equity data | Yahoo via yfinance | SQLite cache for fundamentals (24 h) and prices (1 h). Check timestamps |

Mainland issuer filings require a host provider or an issuer report. Other adapters have no persistent response cache.

[Tools](tools.md) · [Sources & evidence](sources-research.md) · [Index](README.md)

[Apple FY24/25 · Eastmoney A shares · Yahoo Finance](sources-research.md)
