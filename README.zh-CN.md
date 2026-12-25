<div align="center">

# Fintech Equity Research

**跨市场研究，让每个数字可复核**

[![Release](https://img.shields.io/github/v/release/fredtai/fintech-equity-research)](https://github.com/fredtai/fintech-equity-research/releases/latest)
[![Research checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml/badge.svg)](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-126754)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

为股票分析师、投资组合团队和金融应用开发者设计。把美股、港股与 A 股放在同一套研究流程里，逐项说明数据来源、会计口径和估值假设。

**[下载多语言工作台](https://github.com/fredtai/fintech-equity-research/releases/latest/download/global-workbench.html) · [团队试点](docs/pilot.md)**

**[Download ZIP](https://github.com/fredtai/fintech-equity-research/releases/latest)　 · 　[Research handbook](docs/README.md)　 · 　[MCP tools](docs/tools.zh-CN.md)**

[下载交互演示](https://github.com/fredtai/fintech-equity-research/releases/latest/download/research-demo.html) · [查看路由评测](docs/evaluation.zh-CN.md) · [v3.6 · DDM / MAE / SQLite](docs/history.md)

[![银行同业交互演示](assets/screenshots/peer-review.png)](https://github.com/fredtai/fintech-equity-research/releases/latest/download/research-demo.html)

## 净息差更高，银行就值得更高的市净率吗？

> 比较 JPM、0939.HK 和 600036.SS 的净息差与不良率。先核对财报，再算合理市净率，最后跟踪可能推翻投资逻辑的变化。

规划器会排好核验、比较、估值和跟踪的顺序。选择一家作为目标后，剩下两家同业可以逐项比较，但样本量不足以给出分位排名。报告会明确还缺什么证据。

## 从研究问题到估值依据

| | |
|---|---|
| **拆解复合问题** | 识别 18 类意图，继承追问中的标的和期间，保留用户明确排除的步骤。 [Planner](docs/architecture.md) |
| **筛选真正可比的同行** | 12 个行业组、26 项指标，逐项显示有效样本、剔除原因和四分位数。 [KPI](docs/industries/catalog.md) |
| **检验价格背后的假设** | 用 DCF、反向 DCF、盈利能力估值和模拟测试假设，按行业选择合理市净率、EV/EBITDA 或 P/AFFO。 [Models](docs/industries/README.md) |

## 快速开始

推荐 Python 3.11 或 3.12。规划器和计算演示仅依赖标准库。

```bash
git clone https://github.com/fredtai/fintech-equity-research.git
cd fintech-equity-research
python -m scripts.planner "比较 JPM、0939.HK 和 600036.SS 的净息差与不良率。先核对财报，再算合理市净率，最后跟踪可能推翻投资逻辑的变化。"
python scripts/valuation.py --demo
python scripts/forensic.py --demo-healthy
```

本地代理使用仓库的 .mcp.json 和同一 Python 环境。托管代理加载 SKILL.md 并接入自己的数据工具。下载后直接打开 docs/index.html 可体验交互式同行对比。

```bash
python -m pip install -r requirements.txt
```

[/probe](commands/probe.md) · [/dive](commands/dive.md) · [/value](commands/value.md) · [/track](commands/track.md) · [/landscape](commands/landscape.md) · [SKILL.md](SKILL.md)

## 来源与范围

23 个 MCP 工具涵盖研究规划、财报、公告、宏观、行业比较及监控。FRED CSV 和个股新闻支持免密钥访问。SEC 可能限制请求，备用索引不等于原文核验。行业归属与可比样本需要提供证据。数据供应商的使用许可与代码许可分别适用。

[Data sources](docs/data-sources.zh-CN.md) · [Live checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/live.yml) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

## Credits

[Valuation methodology](https://github.com/rollingSirius/equity-research-skill) · [Signal format inspiration](https://github.com/yennanliu/InvestSkill) · [Anthropic skill library](anthropic-equity-research-skills/NOTICE.md) · [License and attribution](NOTICE.md)

仅供研究。示例假设不构成投资建议。
