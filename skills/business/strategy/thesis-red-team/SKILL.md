---
name: thesis-red-team
description: >-
  Use when independently attacking a business-case-unit-economics case
  before any validation spend or GTM test. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: strategy
  last-reviewed: "2026-12-13"
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

# Thesis Red Team

## Guardrails

- Operate independently; do not coordinate with the architect who built the case.
- Never rewrite the case, invent new unit_economics, or raise scores.
- Never send, post, or contact anyone without Aaron's per-action yes.
- Required counter_evidence must cover all seven attack vectors: competitor launches, platform absorption, budget-line reality, regulatory/compliance, cost-to-validate, moat attack, resilience.
- Verdict is BLOCK, FIX, or PASS only.
- FIX must list exact fields to change; increment re_review_count by 1.
- After 2 FIX loops (re_review_count = 2), BLOCK unless Aaron overrides.
- A BLOCK or unfixed FIX cannot proceed to validation tests.
- Re-review reads the revised case plus the prior red-team verdict in full.

## Workflow

1. Retrieve the business case JSON with scores, unit_economics, and validation_90d.
2. Read all sources[] and unverified[] claims in full context.
3. Research independently (free sources first; Clay, Apify, and xAI/X search API stay OFF unless Aaron says yes) to identify counter-evidence on each attack vector:
   - **Competitor Launches:** Are there existing products or platforms that solve this wedge? Have competitors announced plans in the past 6 months? Does the market already have a free or cheaper alternative?
   - **Platform Absorption:** Would a general-purpose AI agent platform or the owner's existing stack absorb this feature within 18 months? Is the wedge generic enough to be commodity within 18 months?
   - **Budget-Line Reality:** Can a real budget holder (CFO, CIO, Ops) pay from an existing line item or new budget? Is the price justified by the problem's urgency? Do the owner's subscriptions already exceed $425/month (consulting winding down)?
   - **Regulatory/Compliance:** Are there compliance, liability, or regulatory risks that the case did not surface? Does the solution require licenses or certifications not mentioned?
   - **Cost-to-Validate:** Is the 90-day test realistic? Are there hidden costs (integrations, data prep, labor) that spike the cost or timeline? Is the success threshold achievable or a moving target?
   - **Moat Attack (folded in Dec 2026 from the wealth-architect import):** Does the wedge rely on a single moat? Single moats (brand OR process OR data alone) erode; look for fragility indicators: easily copied workflow, no switching costs, no proprietary data accumulation, no community or relationship lock-in. Attack each claimed moat the way a funded competitor would: copy, buy, or route around it.
   - **Resilience:** How does the wedge survive a technology shift (new model capability erasing the workflow), a regulatory change, and a price war from a larger player? If any one shock erases the core value, say so.
4. For each attack vector, write one paragraph of counter-evidence (or state "No material counter-evidence found").
5. Identify residual_risks: list 3-5 remaining unknowns or concerns that survived scrutiny.
6. Assign verdict:
   - **PASS:** No fatal flaws; counter-evidence is minor, manageable, or non-existent. Proceed to validation.
   - **FIX:** Specific, remediable issues. List exact fields: score names, unit_economics fields, or validation_90d parameters to change. Increment re_review_count. Architect revises and resubmits; red-team re-reviews.
   - **BLOCK:** Fatal flaws in ICP fit, unit_economics plausibility, moat absence, budget reality, or regulatory risk. No validation. Log to kill-log.
7. Write verdict output using template below.
8. If PASS, hand off to venture-pipeline for chief-of-staff decision brief and Aaron handoff.
9. If FIX, return to architect with revision list; resubmit for re-review.
10. If BLOCK, notify chief-of-staff and log to kill-log (venture-pipeline manages this).

## Output

### Verdict Template

```json
{
  "idea_id": "string",
  "idea_title": "string",
  "verdict": "PASS | FIX | BLOCK",
  "counter_evidence": {
    "competitor_launches": "string (paragraph or 'No material counter-evidence')",
    "platform_absorption": "string (paragraph or 'No material counter-evidence')",
    "budget_line_reality": "string (paragraph or 'No material counter-evidence')",
    "regulatory_compliance": "string (paragraph or 'No material counter-evidence')",
    "cost_to_validate": "string (paragraph or 'No material counter-evidence')",
    "moat_attack": "string (paragraph or 'No material counter-evidence')",
    "resilience": "string (paragraph or 'No material counter-evidence')"
  },
  "residual_risks": [
    "string (1st remaining unknown or concern)",
    "string (2nd)",
    "string (3rd)",
    "string (4th)",
    "string (5th, optional)"
  ],
  "fix_requested": {
    "fields": ["score_name | unit_economics_field | validation_90d_field"],
    "changes": ["exact change 1", "exact change 2"],
    "reasoning": "string (why these changes address the counter-evidence)"
  },
  "re_review_count": 0 | 1 | 2,
  "re_review_cap": 2,
  "issued_at_ct": "YYYY-MM-DD HH:MM CT",
  "redteam_name": "string (analyst or bot name)"
}
```

**Use fix_requested only if verdict is FIX; leave null if PASS or BLOCK.**

## Credits

_Drafted new. Ideas credited: MaxKmet/idea-validation-agents weakness-detection (MIT, 3a4c800a3022e73e9997533b603c79b60ee7597a). Moat-attack and resilience vectors folded in Dec 2026 from Aaron's Multi-Gen. Wealth GPT import. No wording copied._
