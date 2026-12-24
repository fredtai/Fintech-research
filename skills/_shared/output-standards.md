# Output Standards — Mandatory for Every Routed Analysis

All commands end here. Copy the blocks below; never improvise the structure.

## 1. Data & Sources Header (EVERY analysis — opens the report)

```
Data & Sources:
- Prices/Fundamentals: <tool + ticker + as-of date>
- Financials: <period used, e.g. FY2025 + Q3-2026 interim>
- Filings/News: <source + date>
- Macro: <series + date>
```

## 2. Signal Block (REQUIRED for /dive, /value, /track)

Copy the template from `skills/_shared/signal-block.md` verbatim, then fill:

```
━━━━━━━━━━━━━━━━━━
📊 SIGNAL BLOCK
━━━━━━━━━━━━━━━━━━
Signal: BULLISH | NEUTRAL | BEARISH
Score: X/10
Confidence: High | Medium | Low
Horizon: <timeframe>
Action: <one line>
Conviction: <what would change this call>
━━━━━━━━━━━━━━━━━━
```

## 3. Machine-Readable JSON Footer (REQUIRED with the Signal Block)

```json
{"ticker": "...", "signal": "...", "score": 0, "confidence": "...", "horizon": "...", "action": "...", "as_of": "...", "fintech_equity_research": "1"}
```

## 4. Plain-Language Summary (普通投资者解读 — REQUIRED)

- 2-4 sentences, no jargon. What does this mean for a normal investor? What should they watch?

## 5. Thesis Invalidation + Key Variables (REQUIRED for /dive, /track)

List the 3-5 tracking variables that would break the thesis, with sources for each.

## 6. Glossary (on first use of a technical term)

Append `*(中文解释)*` inline or a short glossary table at the end.
