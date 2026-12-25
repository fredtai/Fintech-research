---
description: "Single-company deep analysis — business model, forensics, earnings, management (HK-enhanced with AH spread)"
argument-hint: "[ticker] [optional: skill name or what to analyze]"
---

If this step came from a research plan, follow its assigned skill directly. Reuse previous evidence, skip the menu and let the parent combine the output.

The user invoked `/dive`. This is the single-company deep-work category.

**Step 0 — Data layer.** Fetch data per `skills/_shared/data-access.md` (detect MCP vs hosted mode first). Never start analysis without the field checklist.

**Step 1 — Routing.**
- Comparison and sector benchmarks → `skills/dive/peers.md`. For compound instructions follow the plan in `SKILL.md`.
- Trigger words 造假/排雷/可信度/Beneish/Altman/manipulat/credibility → skip menu, go straight to `skills/engines/forensic-check.md` (runs `scripts/forensic.py`).
- If `$ARGUMENTS` clearly names a lens, go straight to Step 3.
- Otherwise, ask the user which lens. Present menu verbatim.

**Step 2 — Menu:**

| # | Skill | Use when |
|---|---|---|
| 1 | `business-model` | how the company makes money, 8-dimension scoring |
| 2 | `financial-forensics` | FCF vs net-income gap, IFRS non-GAAP adjustments |
| 3 | `earnings-scorecard` | post-print: 8-dimension tone + 6 content-integrity checks |
| 4 | `reporting-quality` | IFRS metric drift, ESG disclosure quality |
| 5 | `management` | capital allocation, WVR governance, HK code compliance |
| 6 | `forensic-check` ⭐ | earnings-manipulation + distress screen via engine (`scripts/forensic.py`), A/B/C/D credibility grade |
| 7 | `initiating-coverage` [local-only] | full initiation note (Anthropic library) — hosted mode: compose from lenses 1-5 |
| 8 | `earnings-preview` [local-only] | pre-print preview (Anthropic) — hosted mode: state known guidance + scenarios |
| 9 | `earnings-analysis` [local-only] | post-print (Anthropic) — hosted mode: use `earnings-scorecard` (#3) instead |
| 10 | `model-update` [local-only] | financial model update (Anthropic) — hosted mode: manual |

Earnings disambiguation: pre-print vs post-print unknown → ask ONE question before routing to 3 vs 8.

**Step 3 — Load and follow:**
- 1 → `skills/dive/business-model.md`
- 2 → `skills/dive/financial-forensics.md`
- 3 → `skills/dive/earnings-scorecard.md`
- 4 → `skills/dive/reporting-quality.md`
- 5 → `skills/dive/management.md`
- 6 → `skills/engines/forensic-check.md` → `python3 scripts/forensic.py --config financials.json --company <TICKER>` (hosted mode: manual inputs per the engine file)
- 7-10 → respective Anthropic skills in `anthropic-equity-research-skills/`

If no ticker provided, ask for one first.

---

## CRITICAL: Output Standards

**Every /dive output MUST include:**

### 1. Data & Sources Header
```markdown
## Data & Sources
| Field | Value |
|-------|-------|
| **As of** | <date> |
| **Source** | yfinance, SEC EDGAR, HKEX |
| **Confidence** | HIGH/MEDIUM/LOW |
```

### 2. Signal Block
End with standardized signal (see `skills/_shared/signal-block.md`) + machine-readable JSON footer + thesis-invalidation variables — full contract in `skills/_shared/output-standards.md`.

### 3. Plain-Language Summary (普通投资者解读)
**MANDATORY** - Explain findings in plain language:

```markdown
## 普通投资者解读 (Plain-Language Summary)

**这家公司是做什么的？**
[1-2 sentences, use analogy]

**财务健康吗？**
[Green/Yellow/Red + reason]

**最大的风险是什么？**
[Use everyday language]

**现在适合买入吗？**
[Clear yes/no/maybe + conditions]
```

### 4. Glossary (术语解释)
If using >3 technical terms, include glossary table.
