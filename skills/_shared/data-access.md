# Data Access Adapter — Two Modes, One Methodology

Every skill fetches the **same fields** through whichever data layer the host provides. Pick the mode first, then follow the field mapping. **Never fail silently** — if a field is unavailable in your mode, state it in the Data & Sources header.

## Mode Detection (do this once per session)

- **MCP mode** — the local `fintech-equity-data` server tools are available (local agents: Claude Code, Copilot CLI, Cursor, Windsurf, or any host with MCP). Confirm with one cheap call (`fiscal_calendar(action="list")`).
- **Hosted mode** — no local process can run (Kimi, ChatGPT, web agents). Use the host's own market-data plugin/tooling (e.g., iFinD, Yahoo Finance, quote cards) as the data layer.

## Field Mapping

| Field needed | MCP mode (local) | Hosted mode (host plugin) |
|---|---|---|
| Current price, market cap | `get_ticker_info` | host quote/fundamentals tool |
| Price history (momentum) | `get_price_history` | host K-line/history tool |
| Financial statements (multi-year) | Use `get_annual_financials` for a single-source snapshot and verify against issuer filings. `get_ticker_info` provides a snapshot only. | host financial-statement tool |
| US annual balance sheet control | `cross_check_financials(ticker)` compares USD assets and equity for mapped 10-K issuers. Report both dates and accession. Only `matched` passes. Investigate `mismatch` before using either figure. Label `unavailable` explicitly. | compare issuer filing and independent feed |
| US filings | `get_sec_filings` with edgar, submissions or yahoo. On failure retain the reason and try the next index. Inspect the linked filing before citing. | host filings/EDGAR tool |
| HK announcements | `get_hkex_disclosures` | host announcements tool |
| Macro series (rates, CPI) | `get_macro_data` via FRED API or keyless CSV | host macro tool |
| News + sentiment | `get_news_signals` via newsapi, rss or yahoo (ticker) | host news tool |
| AH spread | `get_ah_spread` | compute from two host quotes (A-share vs H-share) |
| Batch screening | `batch_ticker_info` (≤10) | host screener tool |
| Fiscal calendar | `fiscal_calendar` | host calendar tool or manual |

## Hosted-Mode Field Extraction Checklist

When the host returns nested/dict data, extract these minimum fields before analysis:

```
price, market_cap, shares_outstanding,
revenue[], operating_income[], net_income[], fcf[],   # 3-5 years + latest interim
total_debt, cash, roe, roic, gross_margin,
sector, currency, reporting_period (exact!)
```

## Rules

- Treat `mock: true`, errors and missing fields as unavailable. Never feed synthetic values into ratings, valuations or recommendations. Check each batch item individually.
- Check `regularMarketTime` before using `regularMarketPrice`. Cached fundamentals can be up to 24 hours old. For AH spreads use same-date closes in a common currency.

1. **Latest period first** — most recently published reporting period; never training data. State the exact period in the Data & Sources header.
2. **Cross-market tickers** — HK: `0700.HK`; A-share: `600519.SS` / `000858.SZ`; US: plain ticker.
3. **Token discipline** — prefer batch over repeated single calls; prefer pre-aggregated ratios over raw statements; cap rows (price history ≤100, batch ≤10, SQL ≤20).

For explicit annual checks, use `cross_check_financials("AAPL","apple",2025)` for the unaudited FY25 issuer statement (also FY24 comparative column), or `cross_check_financials("600519.SS","eastmoney",2024)` for a mainland consolidated vendor comparison. Keep both separate from SEC verification. See [source boundaries](../../docs/sources-research.md).

For MSFT use the FY25 issuer report for FY24 and FY25 controls. Read statement_versions for observed changes. Only request refresh when archiving local snapshots is intended. Confirm revisions against issuer notices. See [versioning](../../docs/history.md).
