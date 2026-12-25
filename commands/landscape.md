---
description: "Macro research — CN-HK-US tri-polar rates, trade flows, labor market"
argument-hint: "[optional: topic or skill name]"
---

If this step came from a research plan, follow its assigned skill directly. Reuse previous evidence, skip the menu and let the parent combine the output.

The user invoked `/landscape`. This is macro research category.

**Step 0 — Data layer.** Fetch data per `skills/_shared/data-access.md` (detect mode first).

**Step 1 — Routing.**
- If `$ARGUMENTS` matches a skill, go straight to Step 3.
- Otherwise, present menu.

**Step 2 — Menu:**

| # | Skill | Use when |
|---|---|---|
| 1 | `yield-curve` | CN-HK-US rates, HIBOR-LIBOR linkage, currency peg stress |
| 2 | `trade-flows` | trade and capital flows, Stock Connect north/south flow |
| 3 | `labor-market` | CN-HK-US labor conditions and cost pressures |

**Step 3 — Load and follow:**
- 1 → `skills/landscape/yield-curve.md`
- 2 → `skills/landscape/trade-flows.md`
- 3 → `skills/landscape/labor-market.md`

All landscape outputs open with the Data & Sources header and end with a plain-language summary (`skills/_shared/output-standards.md`).
