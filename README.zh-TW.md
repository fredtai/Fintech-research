<div align="center">

# Fintech Equity Research

**跨市場研究，讓每個數字都能核對**

[![Release](https://img.shields.io/github/v/release/fredtai/fintech-equity-research)](https://github.com/fredtai/fintech-equity-research/releases/latest)
[![Research checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml/badge.svg)](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-126754)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

為股票分析師、投資組合團隊與金融應用開發者設計。用同一套方法比較美股、港股與 A 股，逐項說明資料來源、會計基礎與估值假設。

**[下載多語工作台](https://github.com/fredtai/fintech-equity-research/releases/latest/download/global-workbench.html) · [團隊試點](docs/pilot.md)**

**[Download ZIP](https://github.com/fredtai/fintech-equity-research/releases/latest)　 · 　[Research handbook](docs/README.md)　 · 　[MCP tools](docs/tools.zh-TW.md)**

[下載互動示範（簡體中文）](https://github.com/fredtai/fintech-equity-research/releases/latest/download/research-demo.html) · [路由評測](docs/evaluation.zh-CN.md) · [v3.6 · DDM / MAE / SQLite](docs/history.md)

## 淨息差較高，銀行就值得更高的股價淨值比嗎？

> 比較 JPM、0939.HK 與 600036.SS 的淨息差與不良貸款率。先核對財報，再計算合理 P/B，最後追蹤可能推翻投資假設的變化。

規劃器將問題拆成核對、比較、估值與追蹤。選定一家為目標後，其餘兩家同業可逐項比較，但不足以計算排名。報告會指出缺少的證據。

## 研究流程

| | |
|---|---|
| **拆解複合問題** | 支援 18 種研究意圖，沿用追問中的標的與期間，辨識使用者排除的步驟。 [Planner](docs/architecture.md) |
| **選擇可比同業** | 12 個產業組別、26 項指標，列出有效樣本、排除原因與四分位數。 [KPI](docs/industries/catalog.md) |
| **檢驗價格假設** | 以 DCF、反向 DCF、獲利能力與模擬檢驗假設，依產業選擇合理 P/B、EV/EBITDA 或 P/AFFO。 [Models](docs/industries/README.md) |

## 快速開始

建議使用 Python 3.11 或 3.12。規劃器與計算示範只需要標準函式庫。

```bash
git clone https://github.com/fredtai/fintech-equity-research.git
cd fintech-equity-research
python -m scripts.planner "比較 JPM、0939.HK 與 600036.SS 的淨息差與不良貸款率。先核對財報，再計算合理 P/B，最後追蹤可能推翻投資假設的變化。"
python scripts/valuation.py --demo
python scripts/forensic.py --demo-healthy
```

本機代理使用 .mcp.json 及相同的 Python 環境。託管代理載入 SKILL.md 並提供財務資料工具。下載後開啟 docs/index.html 可體驗互動式同業比較。

```bash
python -m pip install -r requirements.txt
```

[/probe](commands/probe.md) · [/dive](commands/dive.md) · [/value](commands/value.md) · [/track](commands/track.md) · [/landscape](commands/landscape.md) · [SKILL.md](SKILL.md)

## 資料與限制

23 個 MCP 工具涵蓋研究規劃、財報、公告、總體經濟、同業與監控。FRED CSV 與個股新聞可免金鑰使用。SEC 可能限制請求，備用索引無法證實原文。產業與同業歸屬需提供證據，供應商的資料授權與程式碼授權分別適用。

[Data sources](docs/data-sources.zh-TW.md) · [Live checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/live.yml) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

## Credits

[Valuation methodology](https://github.com/rollingSirius/equity-research-skill) · [Signal format inspiration](https://github.com/yennanliu/InvestSkill) · [Anthropic skill library](anthropic-equity-research-skills/NOTICE.md) · [License and attribution](NOTICE.md)

僅供研究，範例假設不構成投資建議。
