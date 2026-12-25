<div align="center">

# Fintech Equity Research

**Cross-market equity research you can audit**

[![Release](https://img.shields.io/github/v/release/fredtai/fintech-equity-research)](https://github.com/fredtai/fintech-equity-research/releases/latest)
[![Research checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml/badge.svg)](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-126754)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

Compare US, Hong Kong and mainland Chinese companies with a clear record of the source, accounting basis and valuation assumptions behind each conclusion. Built for analysts, portfolio teams and developers working with MCP agents.

**[Try the global workbench](https://github.com/fredtai/fintech-equity-research/releases/latest/download/global-workbench.html) · [Team pilots](docs/pilot.md)**

**[Download ZIP](https://github.com/fredtai/fintech-equity-research/releases/latest)　 · 　[Research handbook](docs/README.md)　 · 　[MCP tools](docs/tools.md)**

[Download interactive demo (Chinese)](https://github.com/fredtai/fintech-equity-research/releases/latest/download/research-demo.html) · [Routing evaluation](docs/evaluation.zh-CN.md) · [v3.6 · DDM / MAE / SQLite](docs/history.md)

[![Global research workbench](assets/screenshots/global.png)](docs/pilot.md)

## Can a higher net interest margin justify a premium to book value?

> Compare JPM, 0939.HK and 600036.SS on NIM and NPL. Check the filings first, estimate justified P/B, then list what would invalidate the thesis.

The planner orders the work, flags missing inputs and reuses evidence across tasks. With only two peers it shows individual ratios and withholds a percentile. The analyst can see exactly what more is needed.

## What you can do

| | |
|---|---|
| **Plan compound questions** | Carry tickers and periods into follow-ups, separate excluded tasks and order 18 research intents. [Planner](docs/architecture.md) |
| **Build a defensible peer set** | Map local classifications into 12 research groups. Compare 26 sector KPIs with sample counts, exclusions and quartiles. [KPI](docs/industries/catalog.md) |
| **Test the price** | Compare DCF and reverse DCF, model earnings power, run simulations or use justified P/B, EV/EBITDA and P/AFFO. [Models](docs/industries/README.md) |

## Quick start

Run locally with Python 3.11 or 3.12. The planner and calculation demos need only the standard library.

```bash
git clone https://github.com/fredtai/fintech-equity-research.git
cd fintech-equity-research
python -m scripts.planner "Compare JPM, 0939.HK and 600036.SS on NIM and NPL. Check the filings first, estimate justified P/B, then list what would invalidate the thesis."
python scripts/valuation.py --demo
python scripts/forensic.py --demo-healthy
```

Connect a local MCP host using the included .mcp.json and the same Python environment. For hosted agents, load SKILL.md and supply a financial data provider. Open docs/index.html locally for an interactive illustration.

```bash
python -m pip install -r requirements.txt
```

[/probe](commands/probe.md) · [/dive](commands/dive.md) · [/value](commands/value.md) · [/track](commands/track.md) · [/landscape](commands/landscape.md) · [SKILL.md](SKILL.md)

## Data and scope

23 MCP tools cover research planning, financial statements, filings, macro series, peer analysis and diagnostics. FRED CSV and ticker news feeds work without API keys. SEC access varies. A secondary filing link does not prove that a report was verified. The tool requires issuer evidence and compatible peer inputs. Data licenses are separate from the source code license.

[Data sources](docs/data-sources.md) · [Live checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/live.yml) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

## Credits

[Valuation methodology](https://github.com/rollingSirius/equity-research-skill) · [Signal format inspiration](https://github.com/yennanliu/InvestSkill) · [Anthropic skill library](anthropic-equity-research-skills/NOTICE.md) · [License and attribution](NOTICE.md)

For research use. Examples use illustrative assumptions and do not constitute investment advice.
