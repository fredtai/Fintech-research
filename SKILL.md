---
name: fintech-equity-research
description: Use when the user asks about stocks, equities, valuation, earnings, financial statements, or market analysis for US, HK, or CN markets. Handles single-stock deep dives, thematic sector screening, portfolio/thesis tracking, macro landscape analysis, valuation (DCF/EPV/EVA), and forensic earnings-quality checks (Beneish/Altman). Free, self-hosted, MCP or hosted mode. 当用户询问股票、估值、财报、财报质量、选股筛选、持仓跟踪或宏观市场分析（美股/港股/A股）时使用本技能。
license: MIT
version: 3.3.0
displayName: Fintech Equity Research
author: fredtai
tags:
  - equity-research
  - valuation
  - forensic-accounting
  - financial-analysis
  - us-hk-cn-markets

metadata:
  data-classification: public
  network-egress:
    - "https://query1.finance.yahoo.com"
    - "https://query2.finance.yahoo.com"
    - "https://data.sec.gov"
    - "https://www.sec.gov"
    - "https://www.reutersagency.com"
    - "https://www.ft.com"
    - "https://feeds.bloomberg.com"
    - "https://www1.hkexnews.hk"
    - "https://api.stlouisfed.org"
    - "https://newsapi.org"
  scopes:
    - read:market-data
    - read:financial-statements
    - read:filings
    - read:macro-data
    - write:local-cache
  env-required: optional
  env-vars:
    - FRED_API_KEY
    - NEWS_API_KEY
  third-party-licenses:
    - package: anthropic-equity-research-skills
      license: Apache-2.0
      source: github.com/anthropics/financial-services
      attribution: vendored with LICENSE and NOTICE preserved in-tree
    - package: equity-research-skill valuation engine
      license: MIT
      source: github.com/rollingSirius/equity-research-skill
      attribution: rewritten in scripts/valuation.py; credit in source header
---

# Fintech Equity Research Toolkit

A free, self-hosted equity research agent for US · HK · CN markets. Works in two modes: **MCP mode** (local agents — a local `fintech-equity-data` server supplies data) and **hosted mode** (cloud agents — the host's own market-data plugin supplies the same fields; methodology is unchanged, see `skills/_shared/data-access.md`). Core valuation/forensic engines are pure Python stdlib — zero dependencies.

---

## 🎯 Master Intent Map — SINGLE ROUTING AUTHORITY

**This table is the only routing rulebook.** Match the user's request to exactly one row (top-to-bottom priority). Command files live in `commands/`; the referenced skill file in `skills/` then takes over.

| User intent（中英触发词） | → Command | → Skill file | Output standard |
|---|---|---|---|
| Idea discovery · 选股/筛选/主题/概念/供应链/替代方案 | `/probe` | `skills/probe/themes.md` | Data & Sources + summary |
| Deep-dive · 深度分析/商业模式/基本面/这家公司怎么样 | `/dive` | `skills/dive/business-model.md` | Full standards |
| Earnings call · 财报/业绩/电话会/earnings | `/dive` | `skills/dive/earnings-scorecard.md` | Full standards |
| Forensics · 财务造假/排雷/可信度/Beneish/Altman/造假了吗 | `/dive` | `skills/engines/forensic-check.md` | Full standards + Signal Block |
| Valuation · 估值/值多少钱/目标价/DCF/合理价格 | `/value` | `commands/value.md` → `scripts/valuation.py` | Full standards |
| Tracking · 跟踪/持仓/监控/watchlist/thesis | `/track` | `skills/track/watchlist.md` | Full standards |
| Macro · 宏观/利率/收益率曲线/资金流/就业 | `/landscape` | `skills/landscape/yield-curve.md` | Data & Sources + summary |

**Routing rules:**
1. **Exact match wins.** A bare ticker + "analyze/分析" → `/dive` directly, skip the menu.
2. **Ambiguity → ask ONE question** (e.g. "看看小米" = latest earnings? valuation? forensics?), then route.
3. **Pre-print vs post-print earnings** are different skills — ask which side of the print if unclear (pre-print: `commands/dive.md` menu #8 [local-only]; post-print: `skills/dive/earnings-scorecard.md`).
4. Skill files tagged **[local-only]** need the vendored `anthropic-equity-research-skills/` library (MCP mode). In hosted mode use the community skill alternative listed next to them or proceed manually per `skills/_shared/data-access.md`.

**Command menu → output contract:** every command file ends by enforcing `skills/_shared/output-standards.md` (Data & Sources header → analysis → Signal Block where required → JSON footer → plain-language 普通投资者解读 → thesis invalidation variables).

---

## ⛔ Non-Negotiable Rules (MANDATORY on every analysis)

1. **Latest data first.** Always use the most recently published reporting period available from the data source — never rely on memory or training data for financials, prices, or filings. State the exact period used in the Data & Sources header.
2. **Signal Block required.** Every `/dive`, `/value`, and `/track` output MUST end with the standardized Signal Block from `skills/_shared/signal-block.md`, followed by a machine-readable JSON footer, followed by the Plain-Language Summary (普通投资者解读).
3. **Data & Sources header.** Open every analysis with tool names, tickers, and as-of dates.
4. **Thesis invalidation + tracking variables.** Every `/dive` and `/track` must list 3-5 key variables to monitor.

## 🛠️ Command Families (5)

| Command | Trigger | Depth | Flow |
|---|---|---|---|
| `/probe` | thematic discovery 主题/选股 | breadth-first | themes → supply-chain → alt-plays |
| `/dive` | single-stock 单票深挖 | 2-4h depth | menu: business-model · financial-forensics · earnings-scorecard · reporting-quality · management · forensic-check(engine) · [local-only lenses] |
| `/value` | valuation 估值 | 30-45min | args: dcf · reverse · epv · eva · monte-carlo · all → `scripts/valuation.py` |
| `/track` | monitoring 跟踪 | rolling | watchlist · thesis-check · event-radar |
| `/landscape` | macro 宏观 | monthly | yield-curve → trade-flows → labor-market |

Run sub-lenses in parallel where independent; state evidence hierarchy (P0 financials > P1 filings > P2 sentiment).

## ⚙️ Engines (pure stdlib, `scripts/`)

- **Valuation**: 3-scenario DCF, Reverse DCF (implied expectations), EPV, EVA (ROIC vs WACC), Monte Carlo, PVGO, Kelly-lite sizing.
- **Forensic**: Beneish M-Score, Altman Z-Score, cash-flow quality → grade A/B/C/D.

## 📚 Project Structure

```
SKILL.md            ← routing authority + rules (this file)
commands/           ← 5 command dispatchers (route → menu → skill)
config/             ← mode.md (Analyst/PM/Skeptic) · style.md (CN/EN output)
skills/             ← 24 community lenses + _shared standards + engines/
scripts/            ← valuation.py · forensic.py (stdlib only)
mcp-server/         ← local data server (MCP mode only)
prompts/            ← hosted-mode no-data prompt templates
anthropic-equity-research-skills/  ← vendored library [local-only]
docs/               ← architecture.md · data-sources.md · tools.md
```

## Setup

- **Local agents (MCP mode)**: `pip install -r requirements.txt`, then register the server from `.mcp.json` (or `uv run mcp-server/server.py`). Optional keys via env only: `FRED_API_KEY`, `NEWS_API_KEY`.
- **Hosted agents**: install this skill package; data comes from the host's market-data plugin per `skills/_shared/data-access.md`.

## Personalization

- `config/mode.md` — role presets (Analyst default / PM / Skeptic).
- `config/style.md` — default 中文 output with English terms; switch to full EN on request.

## License

MIT. Vendored Anthropic skills Apache-2.0 (see `anthropic-equity-research-skills/LICENSE`); valuation engine adapted from rollingSirius/equity-research-skill (MIT).
