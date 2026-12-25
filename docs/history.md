# 财报版本与模型检验 · v3.6

[研究手册](README.md) · [交互报告](index.html) · [实测记录](https://github.com/fredtai/fintech-equity-research/actions/runs/51748436460)

## 多轮计划

依次向 plan_research 提交“比较苹果和微软2024年毛利率”“再看后者的现金流呢”“改成2023年”。每次传递上一次的 context，第三轮保留 MSFT 和现金流任务。前者、后者要求恰好两个标的。出现 which_issuer 时暂停并澄清。stages 给出可并行的步骤分组，宿主按依赖和数据可用性执行。新话题请清空上下文。

## 数据与版本

- `cross_check_financials("MSFT","microsoft",2025)` 将 [微软年报](https://www.microsoft.com/investor/reports/ar25/index.html) 资产与股东权益按百万美元还原，再与 Yahoo 年表比对。2024 来自同份年报的比较列。期间固定为 6 月 30 日。匹配仅对这些字段有效。
- `statement_versions("MSFT",refresh=True)` 显式抓取 Yahoo 年表。按证券、报告期及来源在本机 mcp-server/statements.db 追加变化的版本。默认只读，按写入顺序返回最近 100 条。truncated 表示还有早期记录，changed 为空值表示没有可供比较的前一版。数据库不会随 ZIP 迁移，升级前请备份。
- observed 记录抓取时间，不能当作市场知悉日期。缺失字段、供应商修订和币种变化都有可能引起差异。只有核实发行人的更正公告后，才可认定为财报重述。

## 银行与保险股利折现

仅适用于能维持分红和满足资本监管的公司。固定增长模型每股价值等于过去一年每股股利 × (1 + 长期增长率) ÷ (股权成本 − 长期增长率)。股利须为正，长期增长率必须低于股权成本。以下是假设演示。

```python
from scripts.evidence import backtest
inputs = dict(model="ddm", dividend_per_share=1, cost_of_equity=.10, growth=.02)
rows = [dict(ticker="EX", as_of="2023-04-01", available_on="2023-03-31",
             outcome_date="2024-04-01", currency="USD", inputs=inputs,
             actual_price=10, source="example", price_source="example")]
print(backtest("bank", rows))
```

MCP 调用 valuation_backtest("bank", rows)。预测 12.75，后续价格 10，绝对百分比误差 27.5%。每批使用同一模型，最多 100 条，输入资料须在预测日或之前可得。由调用方核实数据当时可得性、币种、复权口径、期限与来源。MAPE 为逐条绝对百分比误差均值，bias_pct 为带符号均值。误差反映估值与未来股价的偏离，不含分红收益。

## 汽车行业历史检验

benchmark_history 的 walk_forward 用上一年同行中位数预测下一年目标值，另用目标自身上一年值作基线。仅比较连续且样本充足的年份，按百分点计算平均绝对误差。TSLA 2023–2025 营业利润率的两期检验中，同行模型为 3.569，基线为 2.037。同行为 F、GM 和 RIVN。当前样本回溯有幸存者偏差，报表可能经后续修订。此结果不能证明可交易收益或其他行业表现。
