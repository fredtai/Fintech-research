# Forensic Quick-Check — scripts/forensic.py

The fastest way to answer *"is this company's accounting trustworthy?"*

## When Routed Here

User intent: 财务造假 / 排雷 / 财报可信度 / Beneish / Altman / manipulat / red flags / credibility.

## Execution (MCP mode)

```bash
python3 scripts/forensic.py --config financials.json --company <TICKER>
```

Use verified filings to populate the fields in `DEMO_HEALTHY` with actual issuer data, including cash flow and net income. Set `industry` explicitly. The original Z model assumes public manufacturing firms. Other industries and non-positive income return REVIEW without a composite grade. Do not substitute demonstration values for missing data. In **hosted mode**, extract the 8 Beneish inputs from the host's financial-statement tool (see `skills/_shared/data-access.md` field checklist) and run the same formulas — the math is 20 lines and documented in the script header.

## What It Outputs

1. **Beneish M-Score** — > −1.78 suggests possible earnings manipulation
2. **Altman Z-Score** — < 1.81 distress, 1.81–2.99 grey zone, > 2.99 safe
3. **Cash-flow vs accrual quality** — CFO/NI divergence, receivables growth vs revenue growth
4. **Credibility Grade A/B/C/D** — composite, with the 2-3 specific red flags that drove it

## Interpretation Guide

| Grade | Meaning | Typical action |
|---|---|---|
| A | Clean books | Proceed with full analysis |
| B | Minor flags | Verify flagged items before conviction |
| C | Material concerns | Cut position / size, demand confirmation |
| D | High manipulation risk | Avoid; document the red flags |

## Output Contract

Follow `skills/_shared/output-standards.md`: Data & Sources header (M-Score/Z-Score + inputs + period) → analysis → Signal Block (mandatory) → JSON footer → plain-language summary (普通投资者解读: explain M-Score in one everyday analogy).
