# Research planning · 语义与执行

## 一句话如何变成研究步骤

> 跟踪 JPM、0939.HK 和 600036.SH，估值前比较净息差与不良率，先核对财报。

```bash
python -m scripts.planner "跟踪 JPM、0939.HK 和 600036.SH，估值前比较净息差与不良率，先核对财报"
```

| 环节 | 本例的结果 |
|---|---|
| 提取 | 三个证券代码。上海后缀转为 Yahoo 的 SS。NIM 和 NPL 提示银行业，需要核实归属 |
| 安排 | 财报 → 披露核对 → 同行比较 → 估值 → 跟踪。跟踪虽在句首，也要等研究假设形成 |
| 取数 | 按发行人和报告期复用财报。美股可核对 SEC，港股查港交所，A 股查发行人报告。issuer_report 表示由宿主提供的证据 |
| 执行 | 目标和两家同业可列示各自比率。少于三家有效同业时不输出分位排名。估值如缺少资本成本，须列明缺口 |
| 汇总 | 输出一份带来源、风险、敏感性和跟踪变量的报告。阻塞步骤须明确指出 |

## 任务选择和回归

单个发行人跨期对比走财务分析。显式提到同业或多个发行人时才把跨年对比交给同行分析。美股和沪深汽车样本可用 benchmark_history 计算历史利润率或资本开支占比。跟踪步骤放在本轮研究任务之后。词条按首字符分组，各组保留最长匹配优先顺序。详见[评测报告](evaluation.zh-CN.md)。

## Interface

Call `plan_research(query, context)` via MCP. For a follow-up such as “再看它的现金流”, supply the previous response's `context` object. No conversation is stored. The result includes normalized tickers, periods, metric and model IDs, matched evidence, ordered tasks, conditional predecessors, tool names, exclusions and clarification flags. A host executes the plan. Independent tasks may run concurrently. Fetch each source once **per issuer, period and basis**. Distinct issuers still require distinct observations.

The local planner is a rule-based first pass. It normalizes Unicode, matches longer phrases before shorter ones, detects local negations, and sorts selected tasks by dependency. Unknown names, complex negations, ambiguous acronyms and multiple per-company time ranges need a host review. Do not treat inferred industry as proof of classification. Hosted mode uses the generated table in [SKILL.md](../SKILL.md). The earnings preview workflow is local-only. Hosted agents use issuer guidance and disclosed scenarios.

## Maintenance

- [intents.json](../config/intents.json) defines bilingual phrases, ticker aliases, models and task edges. An `after` edge constrains two selected tasks. It does not select extra work. Each intent points to a real skill file. Test positive, negative and follow-up examples.
- [industries.json](../config/industries.json) owns canonical industry IDs, local codes, metric synonyms, definitions and direction. Keep a raw code and methodology date for each issuer. Increment the catalog version when changing definitions.
- Run `python ci/catalog.py` to rebuild the hosted table and formula reference. CI checks for drift, unknown tools, cycles, duplicate phrases, missing files, invalid financial inputs and broken examples. Run `python -m unittest discover -s tests` for behavioral tests.
- Priority of evidence is issuer filings, then provider financial data, then news context. Pricing and sentiment never validate an accounting balance. [Data adapter](../skills/_shared/data-access.md) · [Output contract](../skills/_shared/output-standards.md) · [Index](README.md).
