---
description: |
  深度估值分析 (Valuation Engine)
  /value dcf <ticker> - 三情景 DCF (Bull/Base/Bear)
  /value reverse <ticker> - 反向 DCF (现价隐含什么增长预期)
  /value epv <ticker> - EPV 盈利能力价值 (Greenwald 三要素)
  /value eva <ticker> - EVA 经济增加值 (ROIC vs WACC)
  /value mc <ticker> - 蒙特卡洛模拟 (概率加权公允价值)
  /value all <ticker> - 运行所有估值方法
---

If this step came from a research plan, follow its assigned skill directly. Reuse previous evidence, skip the menu and let the parent combine the output.

# /value - Valuation Engine

深度估值分析工具。基于 rollingSirius/equity-research-skill (MIT License) 重写，零外部依赖。

## Step 1: 识别子命令

| 子命令 | 功能 | 适用场景 |
|--------|------|---------|
| `dcf` | 三情景 DCF | 常规估值，有明确增长预期 |
| `reverse` | 反向 DCF | 检查市场定价是否过度乐观/悲观 |
| `epv` | EPV/三要素 | 判断是否有护城河，保守估值 |
| `eva` | EVA 经济增加值 | 分析 ROIC vs WACC，是否创造价值 |
| `mc` | 蒙特卡洛 | 不确定性高，需要概率分布 |
| `all` | 全部方法 | 综合估值，生成完整报告 |

## Step 2: 获取输入数据

按 `skills/_shared/data-access.md` 检测模式并取数：
- **MCP 模式**：`get_ticker_info(ticker)` + `get_price_history(ticker, period='1y')`
- **Hosted 模式**：用宿主行情/财报插件取同一组字段（checklist 见 data-access.md），注明来源与报告期

配置中填写 `industry`。银行、保险公司使用 `bank`、`insurance`，采用股权口径盈利能力模型，避免套用企业自由现金流模型。负现金流可出现在预测前期，永续期要求可持续的正现金流。无法满足时应说明局限，不能把负值替换成假设的正值。

## Step 3: 构建假设 (Assumptions)

根据 `skills/dive/` 中相关 lens 的分析结果（建议先跑 `business-model` + `forensic-check`），构建：

```json
{
  "price": <当前股价>,
  "shares": <总股本 (百万)>,
  "net_debt": <净债务 (百万)>,
  "wacc": <加权平均资本成本，通常 8-12%>,
  "terminal_g": <永续增长率，通常 2-3%>,
  "scenarios": [
    {
      "name": "base",
      "prob": 0.5,
      "revenue": [<未来5年营收预测>],
      "fcf_margin": [<对应 FCF 利润率>],
      "fade_years": 5,
      "fade_g_start": 0.10,
      "annual_dilution": 0.01
    },
    {
      "name": "bull",
      "prob": 0.25,
      "revenue": [...],
      "fcf_margin": [...],
      "fade_years": 5,
      "fade_g_start": 0.15
    },
    {
      "name": "bear",
      "prob": 0.25,
      "revenue": [...],
      "fcf_margin": [...],
      "fade_years": 3,
      "fade_g_start": 0.05
    }
  ]
}
```

## Step 4: 运行估值

```bash
python3 scripts/valuation.py --config assumptions.json
```

## Step 5: 输出 Signal Block + 人性化解释

**CRITICAL**: 所有估值结果必须以 Signal Block + 普通投资者解读 结尾：

```
╔══════════════════════════════════════════════════════════╗
║                 VALUATION SIGNAL                         ║
╠══════════════════════════════════════════════════════════╣
║  Fair Value:     $XX.XX (vs Current $XX.XX)               ║
║  Upside:        +XX% / -XX%                               ║
║  Confidence:    [HIGH / MEDIUM / LOW]                      ║
╠══════════════════════════════════════════════════════════╣
║  Signal:        [UNDERVALUED / FAIR / OVERVALUED]        ║
║  Action:        [BUY / HOLD / SELL / AVOID]               ║
╚══════════════════════════════════════════════════════════╝

## 普通投资者解读

**这个估值结果意味着什么？**
[用 1-2 句话解释，避免专业术语]

**为什么市场定价和我们的估算不同？**
- 市场可能假设了更高的增长（如果我们的估值低于市价）
- 或者市场过度悲观（如果我们的估值高于市价）

**关键的"如果"是什么？**
- 如果增长率低于 X%，公允价值将降至 $Y
- 如果 WACC 升至 Z%，公允价值将降至 $W

**适合谁？**
[保守型/激进型/长期持有型]
```

## 术语解释 (Glossary)

| 缩写 | 通俗解释 |
|------|---------|
| **DCF** | 现金流折现：把未来所有利润折算成今天的价值 |
| **WACC** | 资本成本：公司用钱的"利息"，通常是 8-12% |
| **Terminal Value** | 终值：假设公司永续经营，未来所有年份利润的现值总和 |
| **EPV** | 盈利能力价值：假设公司不再增长，只赚"老本"，值多少钱 |
| **EVA** | 经济增加值：公司赚的钱是否超过资本成本（ROIC - WACC） |
| **PVGO** | 增长期权价值：股价中多少比例是在为"未来增长"买单 |
| **Reverse DCF** | 反向 DCF：从当前股价反推，市场隐含了什么增长预期 |

## 常见错误避免

1. **WACC < g**: 必须确保 WACC > terminal growth rate
2. **Probability ≠ 100%**: Bull + Base + Bear 概率之和必须为 100%
3. **TV > 80%**: 如果终值占比超过 80%，说明过度依赖远期假设
4. **Negative FCF**: 如果公司 FCF 为负，DCF 不适用，改用 EV/Sales 或 P/S

## 输出标准

结尾必须含：Data & Sources 头 → Signal Block（上方模板）→ **JSON footer**（格式见 `skills/_shared/output-standards.md`）→ 普通投资者解读 → 反证变量（什么会让这个估值失效）。完整契约见 `skills/_shared/output-standards.md`。

## 相关 Skills

- 估值基础：本文件 Glossary 表
- `skills/dive/financial-forensics.md` - 财报质量检查
- `skills/engines/forensic-check.md` - 估值前置排雷（建议先跑）
- `scripts/valuation.py` - 估值引擎脚本

For sustainable bank or insurance dividends, consider the explicit ddm model. Use valuation_backtest only with dated, sourced assumptions and comparable outcomes. Report forecast horizon and error alongside a baseline where available. See [model checks](../docs/history.md).
