# Architecture & Routing Design

How the pieces fit together, for maintainers and contributors. The **single routing authority** is the Master Intent Map in `SKILL.md` — everything else is an implementation detail.

## Layered Routing

```
User question
    │
    ▼
SKILL.md · Master Intent Map          ← single authority (all agents read this)
    │ intent row: command → skill file → output standard
    ▼
commands/<family>.md                  ← dispatcher: Step 0 data layer · Step 1 route ·
    │                                    Step 2 menu · Step 3 load skill · Step 4 output
    ▼
skills/<family>/<lens>.md           ← methodology: what to analyze, how to score
    │
    ├─→ skills/_shared/data-access.md    ← field mapping (MCP mode vs hosted mode)
    ├─→ skills/_shared/output-standards.md ← Data & Sources · Signal Block · JSON · plain-language
    └─→ scripts/valuation.py · scripts/forensic.py  ← pure-stdlib engines
```

Rules that keep this maintainable:

1. **One authority.** Intent keywords live only in `SKILL.md`. Command files route by skill name / argument matching, never by re-defining keywords.
2. **Every menu row resolves.** A command menu item must point to a file that exists (or be tagged `[local-only]` with a hosted-mode fallback written in the same row).
3. **Every analysis ends the same way.** Whatever the route, output standards are shared (`skills/_shared/output-standards.md`) so downstream readers get a predictable shape.
4. **Two data modes, one methodology.** Skills never name a data tool directly without going through `skills/_shared/data-access.md` — new data sources get added in one place.

## Two Skill Libraries

| Library | Role | Loaded when |
|---|---|---|
| `skills/` (24 + engines) | Community lenses — concise methodology cards | Always in the package |
| `anthropic-equity-research-skills/` | Vendored deep workflows (Apache-2.0) | **[local-only]** MCP mode, lazy-loaded |

Menu rows referencing the vendored library are tagged `[local-only]`; each carries a hosted-mode fallback (use the community lens, or the host's tool).

## Data Layers

- **P0 (authoritative)**: exchange filings — SEC EDGAR, HKEXnews.
- **P1 (accurate)**: market data — quotes/financials (yfinance in MCP mode; host plugin in hosted mode), FRED macro.
- **P2 (context)**: news sentiment (NewsAPI / RSS).

Never mix a P2 "fact" into an earnings call without P0/P1 confirmation. State source tier in the Data & Sources header.

## Token Discipline

- Batch over loop: `batch_ticker_info` ≤10 tickers, `run_sql` ≤20 rows, price history ≤100 rows.
- Aggregate over raw: prefer pre-computed ratios (ROE/ROIC/margins) over parsing full statements when available.
- Cap articles: ≤3 full text fetches per topic — summarize the rest from headlines.
- Prefer P1 market data over P0 filings for routine tracking; reserve P0 for event checks and forensic work.

## Modes & Style

- `config/mode.md` — Analyst (default) / PM / Skeptic role presets.
- `config/style.md` — CN-first output with English terms; full-EN on request.

## Hosted-Mode Notes

Cloud agents (Kimi, ChatGPT, etc.) cannot run the local MCP server or the scripts. For them:

1. Data: host's market-data plugin per `skills/_shared/data-access.md`.
2. Engines: replicate the documented formulas (each engine file lists its inputs/outputs), or use `prompts/stock-eval-prompt.md` for a no-data structured report.
3. `[local-only]` menu rows: use the fallback written in the menu row itself.
