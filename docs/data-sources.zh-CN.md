# 数据来源与优先级

正式披露用于验证报告事实，供应商提供价格和标准化财报，新闻用于事件背景。各来源的数据授权和再分发条款分别适用。

| 研究需求 | 主要来源 | 替代来源与限制 |
|---|---|---|
| 美股披露 | SEC EDGAR | SEC Submissions、Yahoo 披露索引。返回链接不等于核对原文 |
| 年度财报 | SEC 公司事实与 Yahoo 核对 | Yahoo 三表保留日期和币种，明确标注单一来源 |
| 香港公告 | 港交所披露易 | 复核标的和公告原文日期 |
| 宏观 | FRED 密钥 API | 无密钥使用公开 CSV |
| 新闻 | NewsAPI 密钥 API | 通用 RSS，或按代码取 Yahoo 财经 RSS |
| 行情 | yfinance | 基本面缓存 24 小时，行情缓存 1 小时，须检查时间戳 |

A 股原始公告需通过宿主或发行人获取。其他适配器未配置持久化响应缓存。

[Tools](tools.zh-CN.md) · [Sources & evidence](sources-research.md) · [Index](README.md)

[Apple FY24/25 · Eastmoney A shares · Yahoo Finance](sources-research.md)
