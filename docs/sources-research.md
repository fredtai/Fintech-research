# 数据源调研与采用记录

[工具参数](tools.zh-CN.md) · [联通检查](https://github.com/fredtai/fintech-equity-research/actions/workflows/live.yml) · [文档索引](README.md)

## 社区线索与实测结论

| 问题 | 参考实现或公开讨论 | 本项目选择 |
|---|---|---|
| FRED 无密钥 | [pandas-datareader 的 CSV 实现](https://github.com/pydata/pandas-datareader/blob/main/pandas_datareader/fred.py) · [接口变动讨论 #838](https://github.com/pydata/pandas-datareader/issues/838) | 无密钥走公开 FRED Graph CSV，传入窗口并复核日期，过滤缺值，倒序返回。配置密钥时走官方 JSON 接口 |
| SEC 主站拒绝请求 | [OpenBB 的申报索引](https://github.com/openbq-org/OpenBB/blob/develop/openbb_platform/providers/sec/openbb_sec/models/company_filings.py) · [EdgarTools #1351](https://github.com/dgunning/edgartools/issues/1351) | 另支持 SEC Submissions。两个官方入口可能一起受限，不缓存失败，不将空页面标为已验证 |
| 美股公告替代索引 | [yfinance 的 secFilings 实现](https://github.com/ranaroussi/yfinance/blob/main/yfinance/scrapers/quote.py) · [链接可用性讨论 #2222](https://github.com/ranaroussi/yfinance/issues/2222) | 支持 source=yahoo。限制返回的链接域名，缺少有效链接时只提供索引元数据。交付前只测试索引返回链接，不承诺每份原文均可下载 |
| 财报字段缺失 | [OpenBB 的公司事实比较](https://github.com/openbq-org/OpenBB/tree/develop/openbb_platform/providers/sec/openbb_sec/models) · [EdgarTools 单位问题 #2226](https://github.com/dgunning/edgartools/issues/2226) | 单独返回 Yahoo 年度三表，按期末日期关联，保留报告币种，禁止跨期填补。仅当独立的 SEC 核验成功才标记 matched |
| 新闻接口空响应 | [yfinance 社区 #3004](https://github.com/ranaroussi/yfinance/issues/3004) · [OpenBB 的社区供应商讨论 #7414](https://github.com/openbq-org/OpenBB/issues/7414) | 提供按股票代码查询的 Yahoo Finance RSS，保留按主题过滤的通用 RSS。社交声量不参与财报验证 |
| A 股行业覆盖 | [AKShare 接口维护讨论 #7444](https://github.com/akfamily/akshare/issues/7444) | 不用隐式默认板块替代未知分类。保留原标准、代码、业务确认和证据来源。暂未引入额外抓取依赖 |

公开社区提供接口线索，财务事实仍以报告、交易所和发行人为准。未代用户发帖或与第三方联系。

## 访问策略与证据边界

1. [SEC 数据接口](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) 与 [访问政策](https://www.sec.gov/about/developer-resources) 是美股申报的首选。遇到 403 或限流时记录来源不可用，可另查发行人投资者关系页。不要将 Yahoo 的报表与 Yahoo 的公告索引算成两份独立财务证据。
2. 推荐操作顺序是先检查直接来源，缺失后由宿主显式选择备用来源，避免同时重复请求。FRED 无密钥自动选 CSV。NewsAPI 无密钥使用通用 RSS，股票新闻可显式选 yahoo。
3. [首次补充源测试](https://github.com/fredtai/fintech-equity-research/actions/runs/51713301684) 取得 FRED CSV、Yahoo 三张年表与个股 RSS。[第二次测试](https://github.com/fredtai/fintech-equity-research/actions/runs/51713888559) 另取得 Yahoo 披露链接。SEC 直接查询、XBRL 及 Submissions 未完成实时验证。历史样本核验与实时核验分列。NewsAPI 密钥路径有离线契约测试，未验证在线响应。
4. 访问速度见 Actions 步骤摘要。结果受地点、供应商和当日可用性影响。未配置密钥的服务显示 no-key。状态告警不会替代具体数据核验。使用数据前请核对供应商的许可、再分发与商业使用条款。

## v3.5 指定财年核验

[真实样本检查](https://github.com/fredtai/fintech-equity-research/actions/runs/51720123975) 与 SEC 连通结果分别记录。参数明确指定备用来源。年度、币种、字段不全时返回 unavailable，任一字段相差超过 1 个报告货币单位返回 mismatch，暂停使用冲突数字。

| 接口 | 对照来源 | 已测试范围 |
|---|---|---|
| `cross_check_financials("AAPL","apple",2025)` | [苹果 FY25 Q4 官网未审计报表](https://www.apple.com/newsroom/pdfs/fy2025-q4/FY25_Q4_Consolidated_Financial_Statements.pdf) 第 2 页与 Yahoo | 实测 FY2025 总资产、股东权益。支持同份 PDF 的 FY2024 比较列。百万美元换算为美元。仅此处允许 Yahoo 将 9 月最后一个周六标为月末 |
| `cross_check_financials("600519.SS","eastmoney",2024)` | [东方财富资产负债表](https://data.eastmoney.com/bbsj/) 与 Yahoo，参考 [AKShare](https://github.com/akfamily/akshare/blob/main/akshare/stock/finance/stock_report_em.py) | 沪深人民币 A 股 12 月年报，已实测贵州茅台 2024。总资产、总负债、含少数股东权益的合并总权益。没有用归母权益代替总权益 |

苹果报表属于公司发布的历史未经审计材料。东方财富和 Yahoo 属于两个供应商，其底层来源可能重叠。两者的匹配均不能替代监管机构原文、审计意见或最新一期核验。美国 Nasdaq 备选接口试连超时，未纳入正式工具。

微软 FY2025 与 FY2024 的 6 月末余额现可经[官网年报核验](history.md)。访问 SEC 仍可能受限。
