# 行业映射与公式 · Industry reference

由 config/industries.json 生成。映射是项目维护的候选集合。适用范围、来源和输入口径见[行业指南](README.md)。

|行业|ID|US SIC|HK HSICS labels|CN CSRC 2012|CN SW 2021|GICS|Model|Metrics|
|---|---|---|---|---|---|---|---|---|
| 银行 | bank | 6021, 6022, 6029 | 銀行, Banks | J66 | 801780 | 40101010, 40101015 | justified_pb | nim, npl, cet1, roe, cost_income, pb |
| 保险 | insurance | 6311, 6331 | 保險, Insurance | J68 | — | 40301020, 40301030, 40301040 | justified_pb | loss_ratio, combined, roe, pb |
| 软件 | software | 7372 | 軟件, Software | I65 | — | 45103010, 45103020 | ev_ebitda | gross_margin, operating_margin, fcf_margin, rd_ratio, retention, ev_ebitda |
| 半导体 | semis | 3674 | 半導體, Semiconductors | C39 | 801081 | 45301020 | ev_ebitda | gross_margin, rd_ratio, capex_ratio, inventory_days, fcf_margin, ev_ebitda |
| 汽车 | auto | 3711 | 汽車, Automobiles | C36 | 801880 | 25102010 | ev_ebitda | gross_margin, inventory_days, capex_ratio, operating_margin, ev_ebitda |
| 制药 | pharma | 2834 | 藥品, Pharmaceuticals | C27 | 801101 | 35202010 | ev_ebitda | rd_ratio, gross_margin, operating_margin, fcf_margin, ev_ebitda |
| 零售 | retail | 5311, 5411 | 零售商, Retailers | F52 | — | 30101030 | ev_ebitda | inventory_days, gross_margin, operating_margin, same_store, ev_ebitda |
| 电信 | telecom | 4813 | 電訊服務, Telecommunications | I63 | — | 50101020 | ev_ebitda | capex_ratio, ebitda_margin, arpu_growth, leverage, ev_ebitda |
| 电力 | utilities | 4911 | 電力, Electricity | D44 | — | 55101010 | ev_ebitda | capex_ratio, leverage, interest_cover, roe, ev_ebitda |
| 房地产信托 | reit | 6798 | 房地產投資信託, REITs | — | — | 60102510, 60103010, 60104010 | p_affo | occupancy, affo_payout, leverage, p_affo |
| 油气 | oil | 1311 | 石油及燃氣, Oil & Gas | B07 | — | 10102020 | ev_ebitda | reserve_life, capex_ratio, operating_margin, leverage, ev_ebitda |
| 机械 | industrial | 3569 | 機械, Machinery | C34 | 801890 | 20106020 | ev_ebitda | inventory_days, operating_margin, capex_ratio, roic, ev_ebitda |

## 指标字典 · Metrics

|指标|ID|Formula|Unit|Interpretation|
|---|---|---|---|---|
| 净息差 | nim | `net_interest_income / avg_earning_assets × 100` | % | higher |
| 不良率 | npl | `bad_loans / gross_loans × 100` | % | lower |
| 核心一级资本充足率 | cet1 | `cet1_capital / risk_weighted_assets × 100` | % | higher |
| 净资产收益率 | roe | `net_income / avg_equity × 100` | % | higher |
| 成本收入比 | cost_income | `noninterest_expense / operating_income_before_provisions × 100` | % | lower |
| 市净率 | pb | `market_cap / equity` | x | neutral |
| 赔付率 | loss_ratio | `claims / earned_premiums × 100` | % | lower |
| 综合成本率 | combined | `claims_and_expenses / earned_premiums × 100` | % | lower |
| 毛利率 | gross_margin | `gross_profit / revenue × 100` | % | higher |
| 营业利润率 | operating_margin | `operating_income / revenue × 100` | % | higher |
| 自由现金流率 | fcf_margin | `fcf / revenue × 100` | % | higher |
| 研发强度 | rd_ratio | `rd / revenue × 100` | % | neutral |
| 净收入留存率 | retention | `closing_arr_same_cohort / opening_arr × 100` | % | higher |
| 资本开支占比 | capex_ratio | `capex_spend / revenue × 100` | % | neutral |
| 存货周转天数 | inventory_days | `avg_inventory / cogs × 365` | days | lower |
| 同店增长 | same_store | `comparable_sales_change / prior_comparable_sales × 100` | % | higher |
| EBITDA margin | ebitda_margin | `ebitda / revenue × 100` | % | higher |
| ARPU增长 | arpu_growth | `arpu_change / prior_arpu × 100` | % | higher |
| 净债务倍数 | leverage | `net_debt / ebitda` | x | lower |
| 利息保障倍数 | interest_cover | `ebit / interest_expense` | x | higher |
| 出租率 | occupancy | `occupied_area / lettable_area × 100` | % | higher |
| AFFO派息率 | affo_payout | `dividends / affo × 100` | % | neutral |
| P/AFFO | p_affo | `market_cap / affo` | x | neutral |
| 储采比 | reserve_life | `proved_reserves / annual_production` | years | higher |
| 投入资本回报率 | roic | `nopat / avg_invested_capital × 100` | % | higher |
| 企业价值倍数指标 | ev_ebitda | `enterprise_value / ebitda` | x | neutral |
