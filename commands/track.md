---
description: "Position tracking — watchlist, thesis check, event radar (HK-enhanced with Connect flow)"
argument-hint: "[optional: ticker, watchlist, or skill name]"
---

If this step came from a research plan, follow its assigned skill directly. Reuse previous evidence, skip the menu and let the parent combine the output.

The user invoked `/track`. This is position-tracking category.

**Step 0 — Data layer.** Fetch data per `skills/_shared/data-access.md` (detect mode first).

**Step 1 — Routing.**
- If `$ARGUMENTS` matches a skill, go straight to Step 3.
- Otherwise, present menu.

**Step 2 — Menu:**

| # | Skill | Use when |
|---|---|---|
| 1 | `watchlist` | view, add, or remove tracked tickers |
| 2 | `thesis-check` | quarterly thesis review: Intact/Improved/Weakening/Broken |
| 3 | `event-radar` | HKEX announcements, Connect adjustments, short ratio alerts |
| 4 | `thesis-tracker` [local-only] | create/update thesis (Anthropic) — hosted mode: maintain thesis in `thesis-check` format |
| 5 | `catalyst-calendar` [local-only] | forward catalysts (Anthropic) — hosted mode: `event-radar` |
| 6 | `morning-note` [local-only] | desk-style morning note (Anthropic) — hosted mode: not available |

**Step 3 — Load and follow:**
- 1 → `skills/track/watchlist.md`
- 2 → `skills/track/thesis-check.md`
- 3 → `skills/track/event-radar.md`
- 4-6 → respective Anthropic skills

**Step 4 — Output (MANDATORY).** Every `/track` run ends with: Data & Sources header → Signal Block (per `skills/_shared/signal-block.md`) → JSON footer → 普通投资者解读 → thesis-invalidation variables. Full contract: `skills/_shared/output-standards.md`.
