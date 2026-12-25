# Distribution · 全球推广渠道

[Team pilot](pilot.md) · [Repository](https://github.com/fredtai/fintech-equity-research)

## 首发次序与限制

| 渠道 | 目标与动作 | 进入条件 |
|---|---|---|
| [GitHub Releases](https://github.com/fredtai/fintech-equity-research/releases/latest) | 全球工程和金融团队，免费离线演示引导至试点意向 | 安装包、工作台、校验文件、公开咨询说明 |
| [Awesome China MCP](https://github.com/zackchewa/awesome-china-mcp#contributing--贡献) | 中文金融工具用户，申请金融与数据类收录 | 社区项目标识、仓库、用途及认证说明。先确认目录接受多数据源工具 |
| [Glama](https://glama.ai/mcp/servers) 与 [Awesome MCP Servers](https://github.com/punkpeye/awesome-mcp-servers/blob/main/CONTRIBUTING.md) | 全球 MCP 开发者 | 先验证 Glama 条目，再提供真实反向链接并按目录要求申请 |
| [官方 MCP Registry](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/quickstart.mdx) | 长期可发现性 | 合规发布软件包、验证命名空间与所有权、通过 publisher 发布。普通 ZIP 不能直接视为已收录 |
| [Show HN](https://news.ycombinator.com/showhn.html) · [Product Hunt](https://www.producthunt.com/launch) | 开发者产品发布 | 由维护者按当日规则发布，优先使用可直接体验的演示。不得制造投票或虚构客户 |
| [Qiita](https://qiita.com/) · [DEV](https://dev.to/) | 日本及国际技术读者 | 优先发布可复现教程，披露项目关系并遵守推广限制 |

GitHub 之外为候选渠道，不代表已提交、收录或获推荐。先验证合格需求，再考虑广告。按周记录各版本下载增量、明确试点意向、授权数据已就绪的团队、报价及实际付款。下载次数可能包括机器人或重复下载，不能当作独立用户。工作台的 ref 参数只写入本地需求单，不自动发送。

## 可直接使用的投稿草稿

**Show HN – A local equity research workflow that stops on conflicting figures**

I maintain a fork of an equity research toolkit for US, Hong Kong and mainland China workflows. Try changing the dividend growth assumption in the [offline workbench](https://github.com/fredtai/fintech-equity-research/releases/latest/download/global-workbench.html). When growth reaches the required return, the model stops quoting a value. The Python workflow also checks selected annual balance-sheet fields and shows where a human review is still needed. I'd like feedback on handling restatements and reporting dates.

**中文目录候选条目**

| 项目 | 说明 |
|---|---|
| 👥 [Fintech Equity Research](https://github.com/fredtai/fintech-equity-research) | 本地 MCP 工具，支持沪深年度合并报表字段核对、A/H 发行人去重及估值假设检验。<br><sub>本地 stdio，示例无需密钥，部分外部来源需 API Key 及适用授权。</sub> |

**日本語の技術記事案**

「財務データが一致しないときに処理を止める MCP ワークフロー」。本プロジェクトのメンテナーとして、決算期と単位を揃える方法、同一企業の重複上場を除外する手順、配当割引モデルが成立しない場合を紹介します。[コードと実行例](https://github.com/fredtai/fintech-equity-research/blob/main/README.ja.md)。

### Quantitative finance directory

[Awesome Quant submission requirements](https://github.com/wilsonfreitas/awesome-quant/blob/main/CONTRIBUTING.md) call for a concrete use case, implementation evidence, maintenance, support and disclosure of affiliation. Check current entries for duplication before applying.

- Proposed entry — [Fintech Equity Research](https://github.com/fredtai/fintech-equity-research) - `Python` - Compare bank valuation models using identical dated outcomes and audit changing company statements locally.
- Quant use case — A bank analyst can compare the mean absolute percentage error of dividend discount and justified price-to-book models on identical dates. The tool rejects outcomes before forecast dates.
- Public implementation — [paired scoring](../scripts/workflow.py), [tests](../tests/test_workflow.py), [underlying scoring](../scripts/evidence.py). The paired unit test uses synthetic inputs. The [live check](https://github.com/fredtai/fintech-equity-research/actions/runs/51749931194) separately exercises Microsoft balance verification.
- Maintenance and affiliation — Maintained by @fredtai as a fork of [cc-equity-research](https://github.com/prof-little-bear/cc-equity-research). Disclose maintainer affiliation, optional paid implementation work and the separate upstream project. Confirm a public technical support route and current commercial listing rules before submission.
