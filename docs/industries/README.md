# Cross-market peer analysis · 跨市场同行比较

[分类映射与 26 项公式](catalog.md) · [银行](bank.md) · [科技](tech.md) · [返回索引](../README.md)

## 先识别发行人，再选可比业务

本项目的 12 个研究组是用于筛选同行的映射子集。它不代表交易所正式分类，也不内置全市场证券归属。先查标的原始分类、报告期、主营业务和分部收入，再判断是否可比。不要把集团代码当成单一业务的证明。

| 市场 | 本地输入例子 | 分类依据与限制 |
|---|---|---|
| US | SIC 6021 | [SEC SIC](https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list)，申报主体的行业代码。注意控股公司与经营主体差异 |
| HK | HSICS 銀行 / Banks | [恒生行业分类](https://www.hsi.com.hk/eng/indexes/industry-classification)。使用项目列出的行业名称别名，复核具体行业层级和日期 |
| CN | CSRC2012 J66 | [证监会](https://www.csrc.gov.cn/)《上市公司行业分类指引（2012 年修订）》的历史口径。现代行业数据、申万和中上协分类不能直接套用此代码 |
| 跨市场 | GICS 40101010 | [MSCI GICS](https://www.msci.com/indexes/index-resources/gics)，支持表中列出的子行业，分类数据由使用者按授权提供 |

例如 J66 覆盖货币金融服务，不能证明企业是商业银行。C39 同样覆盖大量非芯片企业。先运行 `resolve_industry("CN", "CSRC2012", "J66")` 查看候选组，核对后填写 industry 和 classification_source。未映射的代码返回错误，不自动归到最相近的行业。可用 segment 划分财险与寿险、纯软件与服务、芯片设计与晶圆代工等更细的样本。

## Reproducible input · 示例

以下单位和发行人均为说明算法而构造，只用于本地复算。正式研究必须替换为可追溯的报告数据。

```python
from scripts.industry import benchmark

target = dict(issuer="example-target", ticker="EX0", market="US", standard="SIC",
              code="6021", industry="bank", classification_source="example profile",
              accounting="US GAAP", aligned_basis="annual-NII-v1",
              adjustment_note="example only, identical gross interest and asset definitions",
              currency="USD", basis="FY", period_end="2025-12-31", source="example filing",
              values={"net_interest_income": 2, "avg_earning_assets": 100})
peers = [
    dict(target, issuer=f"issuer-{i}", ticker=f"EX{i}", market=m, standard=s, code=c,
         currency=ccy, accounting=a, values={"net_interest_income": i, "avg_earning_assets": 100})
    for i, (m, s, c, ccy, a) in enumerate([
        ("HK", "HSICS", "銀行", "HKD", "IFRS"),
        ("CN", "CSRC2012", "J66", "CNY", "CAS"),
        ("US", "SIC", "6022", "USD", "US GAAP")], 1)
]
print(benchmark(target, peers, ["nim"])["metrics"]["nim"])
```

目标净息差为 2%，三个独立同业为 1%、2%、3%。中位数 2%，上下四分位为 1.5% 和 2.5%。原始百分位为 50。低不良率通常更好，原始百分位高不等于质量高。MCP 提供同参数的 `industry_benchmark`，最多 200 行。

## 比较规则

- 按 issuer 去重。ADR、H 股和 A 股的不同上市代码须共用同一发行人 ID。用统一的主体范围，记录来源。缺少指标或分母非正时该项为空，按单项披露有效 n。每项至少三家其他发行人才展示四分位数与排名。
- 比较 FY 对 FY 或 TTM 对 TTM，报告期末相差不超过 31 天。不同准则要求相同的 aligned_basis 和双方 adjustment_note。工具不会自动完成 IFRS、CAS 和 US GAAP 调整。用调整前后的报表项目留底，无法调和时就剔除。
- 同一行的比率分子与分母须采用同一币种和数量级。先在本币内计算，不直接比较跨币种金额。市值倍数须使用共同的 price_date。价格和账面值涉及不同币种或存托凭证时，先统一汇率、股数和换股比例。工具不会自动换汇。
- 百分比显示为百分数，差值为百分点。存货天数采用 365 天口径。capex_spend 是正支出额，不能直接复制带符号的报表现金流。周转率、ROE 和 NIM 的平均余额取同一计量期的起止余额均值，若采用日均口径，整组必须一致。
- 百分位为 100 ×（小于目标数值的家数 + 0.5 × 等于目标的家数）/ n。四分位采用包含端点的线性插值。输出代表输入同业样本，不能推广为行业总体。保留 excluded 与成员来源，说明幸存者偏差。

## 估值模型

`industry_valuation(industry, inputs)` 会返回使用的模型、倍数和每股值。以下为稳态或可比估值假设，不能替代 DCF 情景验证。

| 业务 | 公式 | 使用条件 |
|---|---|---|
| 银行、保险 | (roe − growth) / (cost_of_equity − growth) × book_per_share | 比率用小数。增长低于 ROE 和股权成本，账面净资产为正。检查资本约束与分红能力 |
| 权益型 REIT | peer_multiple × affo_per_share | 同业 P/AFFO 中位数，核对经常性维护支出与租赁调整 |
| 其他经营企业 | (peer_multiple × ebitda − net_debt) / shares | 取同口径 EV/EBITDA 中位数。EBITDA 为正，须先调整少数股权、租赁和非经营性资产。研发期药企、亏损企业不宜硬套倍数 |

可比样本不足时，禁止编造 peer_multiple。单独披露外部情景假设。保险的综合成本率适用于财险，不能用于寿险。公用事业需结合监管回报，资源行业须评估商品周期。
