<div align="center">

# Fintech Equity Research

**市場をまたぐ企業分析に、検証できる根拠を**

[![Release](https://img.shields.io/github/v/release/fredtai/fintech-equity-research)](https://github.com/fredtai/fintech-equity-research/releases/latest)
[![Research checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml/badge.svg)](https://github.com/fredtai/fintech-equity-research/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-126754)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

米国株、香港株、中国本土の A 株を調査するアナリスト、運用チーム、金融アプリ開発者向けのツールです。数値の出典、会計基準、評価の前提を記録できます。

**[多言語ワークベンチ](https://github.com/fredtai/fintech-equity-research/releases/latest/download/global-workbench.html) · [チーム向け試行](docs/pilot.md)**

**[Download ZIP](https://github.com/fredtai/fintech-equity-research/releases/latest)　 · 　[Research handbook](docs/README.md)　 · 　[MCP tools](docs/tools.md)**

[デモをダウンロード（中国語）](https://github.com/fredtai/fintech-equity-research/releases/latest/download/research-demo.html) · [ルーティング評価](docs/evaluation.zh-CN.md) · [v3.6 · DDM / MAE / SQLite](docs/history.md)

## 利ざやの大きい銀行ほど、高い PBR が正当化されるのか。

> Compare JPM, 0939.HK and 600036.SS on NIM and NPL. Verify earnings, estimate justified P/B, then monitor the thesis.

プランナーが開示資料の確認、同業比較、株価評価、継続調査の順に作業を整理します。対象企業を除く同業が 2 社なら個別の指標だけを示し、順位の算出に必要な追加データを明示します。

## 調査の流れ

| | |
|---|---|
| **複合的な質問を整理** | 英語と中国語を中心に 18 種類の意図を識別し、前の質問から銘柄や期間を引き継ぎます。 [Planner](docs/architecture.md) |
| **比較対象を選定** | 12 業種と 26 指標に対応。サンプル数、除外理由、四分位数を確認できます。 [KPI](docs/industries/catalog.md) |
| **評価の前提を検証** | DCF、逆算 DCF、収益力、シミュレーションに加え、業種に合わせて理論 PBR、EV/EBITDA、P/AFFO を選べます。 [Models](docs/industries/README.md) |

## クイックスタート

Python 3.11 または 3.12 を推奨します。プランナーと計算例は標準ライブラリだけで動作します。

```bash
git clone https://github.com/fredtai/fintech-equity-research.git
cd fintech-equity-research
python -m scripts.planner "Compare JPM, 0939.HK and 600036.SS on NIM and NPL. Verify earnings, estimate justified P/B, then monitor the thesis."
python scripts/valuation.py --demo
python scripts/forensic.py --demo-healthy
```

ローカル環境では .mcp.json と同じ Python 環境を使います。ホスト環境では SKILL.md を読み込み、金融データを接続します。ダウンロード後、docs/index.html で比較例を操作できます。

```bash
python -m pip install -r requirements.txt
```

[/probe](commands/probe.md) · [/dive](commands/dive.md) · [/value](commands/value.md) · [/track](commands/track.md) · [/landscape](commands/landscape.md) · [SKILL.md](SKILL.md)

## データと制約

23 個の MCP ツールが調査計画、財務、開示、マクロ、同業比較、監視を支援します。FRED CSV と銘柄別ニュースはキーなしで利用できます。SEC はアクセスを制限することがあります。代替索引だけで原文の確認はできません。業種判定には出典が必要です。データの利用条件はコードのライセンスとは別です。

[Data sources](docs/data-sources.md) · [Live checks](https://github.com/fredtai/fintech-equity-research/actions/workflows/live.yml) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

## Credits

[Valuation methodology](https://github.com/rollingSirius/equity-research-skill) · [Signal format inspiration](https://github.com/yennanliu/InvestSkill) · [Anthropic skill library](anthropic-equity-research-skills/NOTICE.md) · [License and attribution](NOTICE.md)

調査目的の資料です。例示した前提は投資助言ではありません。
