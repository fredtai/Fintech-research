# 資料來源與優先順序

以官方申報確認財務事實，供應商提供行情與標準化報表，新聞用於事件背景。各來源的授權與轉載條款分別適用。

| 研究需求 | 主要來源 | 替代來源與限制 |
|---|---|---|
| 美股披露 | SEC EDGAR | SEC Submissions、Yahoo 申報索引。連結無法取代核對原文 |
| 年度財報 | SEC 公司事實與 Yahoo 核對 | Yahoo 三表保留日期與幣別，標記單一來源 |
| 香港公告 | 港交所披露易 | 核對發行人與公告日期 |
| 宏觀 | FRED 金鑰 API | 無金鑰使用公開 CSV |
| 新聞 | NewsAPI 金鑰 API | 通用 RSS 或 Yahoo 財經個股 RSS |
| 行情 | yfinance | 基本面快取 24 小時，行情快取 1 小時，須確認時間戳 |

A 股原始公告需透過宿主或發行人取得。其他介面未配置持久回應快取。

[Tools](tools.zh-TW.md) · [Sources & evidence](sources-research.md) · [Index](README.md)

[Apple FY24/25 · Eastmoney A shares · Yahoo Finance](sources-research.md)
