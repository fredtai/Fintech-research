# 研究规划器评测 · v3.5.0

[研究手册](README.md) · [任务依赖](architecture.md) · [评测脚本](../ci/evaluate.py)

本次评估问题会触发哪些研究任务、先后顺序如何。它不衡量投资结论、模型估值误差、财报答案正确率或开放域语言能力。

| 数据集 | 题数 | v3.4 完整顺序命中 | v3.5 完整顺序命中 | v3.5 微平均精确率 | v3.5 微平均召回率 |
|---|---:|---:|---:|---:|---:|
| 本地中英文回归 | 40 | 32 | 40 | 100% | 100% |
| FinanceBench 初始调优 | 16 | 2 | 16 | 100% | 100% |
| FinanceBench 错误分析后调优 | 21 | 1 | 21 | 100% | 100% |
| FinanceBench 留出样本 | 21 | 1 | 17 | 95.2% | 83.3% |

## 读懂分数

- 本地问题覆盖 18 类意图，含中文繁简体、英文、上下文追问与否定。22 条多任务的完整顺序命中从 16 条升至 22 条。代码序列命中从 39 条升至 40 条。这些样例用于开发和每次 CI 回归。
- 外部问题取自 [FinanceBench 公开样本](https://github.com/patronus-ai/financebench/tree/cc39aeb4afdf33909ee1412188bf89035950c2eb)。项目自行标注路由，仓库仅保存 ID 和路由标签。前两组参与词表修订，第二组修订前为 9/21。留出组按零起始行号除以 7 余 5 选出，未据此调整词条。分组内存在相似题型。留出组仅含 3 条多任务，不能外推到所有用户问题。
- 精确率等于命中意图总数除以预测意图总数，召回率等于命中意图总数除以标注意图总数。留出组分别是 20/21 和 20/24。完整命中要求任务列表与顺序一致。外部题只考任务路由，不考股票代码。每条多轮题只计最后一问。
- 留出组四个错误涉及门店数变化、同公司不同地区销售比较、历史毛利率稳定性、资本密集程度。规划器对缺少明确动词的业务问题仍会漏判。无充分信息时由宿主澄清，禁止凭空补全指标。

## 复算

在仓库根目录运行。公开题文件由评测者单独从上游读取，生产服务不使用问题集。

```bash
python ci/evaluate.py
gh api 'repos/patronus-ai/financebench/contents/data/financebench_open_source.jsonl?ref=cc39aeb4afdf33909ee1412188bf89035950c2eb' --jq .content | base64 -d > /tmp/financebench.jsonl
python ci/evaluate.py /tmp/financebench.jsonl financebench
python ci/evaluate.py /tmp/financebench.jsonl validation
python ci/evaluate.py /tmp/financebench.jsonl holdout
```

基线以 v3.4.0 的 scripts 与 config 配合同一评测脚本和标签复算。在相同云环境，架构文档首例重复 5 组、每组 500 次，取每次调用的组均值中位数，约从 0.31 ms 降至 0.06 ms。计时不含冷启动、模型调用、外部查询和报告生成。词表由 392 条增至 513 条，每个字符只尝试相应首字符下的候选。
