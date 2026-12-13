---
name: business-case-unit-economics
description: >-
  Use when turning a dossier into a business case: ICP, wedge, offer, pricing_hypothesis,
  unit economics, 90-day test, scores, and near-term and long-horizon ranking lists.
  Drafts only.
metadata:
  version: "1.0.0"
  domain-category: strategy
  last-reviewed: "2026-12-13"
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

# Business Case & Unit Economics

## Guardrails

- Require a dossier or equivalent with sources[] array and mom_test signals.
- Never invent unit_economics numbers. Run the Python script first:
  ```
  python3 scripts/unit_economics.py --input <json> --out <json>
  ```
- If scripts/unit_economics.py has not been run successfully for this idea_id, stop immediately. Output only a stop line that names scripts/unit_economics.py. Write no case, no scores, no invented unit_economics, and no near_term_total.
- owner_bot must be one of: growth-architect, seo-improver, code-cheese, e7-client-growth, govcon-capture (via chief-of-staff).
- validation_90d is required; leave no field blank.
- Do not send, post, or contact anyone without Aaron's per-action yes.
- Point to financial-model-architect for three-statement or investor models; this skill does not replace it.

## Workflow

1. Check for a script --out file for this idea_id. If it is missing or the script failed, output only: `STOP: run python3 scripts/unit_economics.py --input <json> --out <json> first.` Then halt. Do not draft a case.
2. Retrieve the dossier JSON with sources[] and mom_test.
3. Define ICP (Ideal Customer Profile): one or two sentence description of who buys.
4. Define wedge: the specific, narrow entry point or feature that solves the problem.
5. Define offer: what will be sold or delivered.
6. Set pricing_hypothesis: price per unit, per month, or per project. State the basis.
7. Write delivery and cost assumptions that will be input to the script: how one unit is delivered, direct costs, labor, and overhead per unit.
8. Run the Python script:
   ```
   python3 scripts/unit_economics.py --input <json> --out <json>
   ```
9. Import the output JSON; extract unit_economics fields: price, cogs_or_delivery_cost, contribution_per_unit, contribution_margin_pct, cac, ltv, ltv_cac, payback_months, time_to_first_revenue_days, monthly_fixed_cost, break_even_units_per_month, sensitivity[].
10. If any field is missing or zero when it should not be, halt and re-run the script with corrected input.
11. Assign all six 0-5 scores using the rubric below (include 4 and 2 when between the 5/3 and 3/0 anchors; time_to_first_revenue: 4=31-60d, 3=61-90d, 2=91-180d, 1=181-365d).
12. Calculate near_term_total = 3*time_to_first_revenue + 3*asset_fit + 2*evidence_strength + 2*margin + 1*validation_cost + 1*moat.
13. Calculate long_horizon_total = 3*moat + 2*margin + 2*asset_fit + 1*evidence_strength + 1*time_to_first_revenue + 1*validation_cost.
14. Define 90-day validation test: what will be tested, cost estimate, success threshold, kill threshold, and owner_bot.
15. Write case output using template below.
16. Create near_term_total and long_horizon_total ranked lists (rank by score descending).
17. Score the GWSS (Generational Wealth Scoring System, folded in Dec 2026 from the wealth-architect import): rate 1-10 on scalability, margin_cashflow_quality, owner_independence, durability, moat_strength, capital_efficiency, transferability_exit, resilience. Weight owner_independence and transferability_exit heaviest (a 4 or less on either caps gwss_weighted at 5). Record gwss in the case JSON.
18. Hand off to thesis-red-team for independent attack.

## Output

### Score Rubric & Formulas

| Dimension | 5 | 3 | 0 |
|-----------|---|---|---|
| **time_to_first_revenue** | <=30d with current assets | 31-90d | >12 months, unknown, or no path |
| **asset_fit** | Tight use of the owner's SDVOSB/VOSB, AI/automation, SEO product, Proxmox lab (no hostnames), Activepieces, or TempleProtocol.ai | Partial fit | No fit |
| **evidence_strength** | >=3 source_quality A/B citations AND at least one mom_test counts signal | Mixed sources | Only complaints/wishes/social or no citations |
| **margin** | Downside: contribution_margin_pct >= 40 AND payback_months <= 3 (if cac > 0) | Base meets, downside misses | Negative or unknown |
| **validation_cost** | 90-day test <= $100 and < 8 hours | <= $500 or <= 20 hours | > $2000 or > 40 hours or unapproved paid tools |
| **moat** | Advantage not easily absorbed by general agent platforms within 18 months | Partial defensibility | Generic platform feature erases wedge in 18 months |

Intermediate scores: time_to_first_revenue 4=31-60d, 3=61-90d, 2=91-180d, 1=181-365d. Other dimensions use 4 or 2 when between the 5/3 or 3/0 anchors.

Intermediate scores: time_to_first_revenue 4=31-60d, 3=61-90d, 2=91-180d, 1=181-365d. Other dimensions use 4 or 2 when between the 5/3 or 3/0 anchors.

**Formula for near-term ranking (speed and asset fit outrank):**
```
near_term_total = 3*time_to_first_revenue + 3*asset_fit + 2*evidence_strength + 2*margin + 1*validation_cost + 1*moat
(maximum 60)
```

**Formula for long-horizon ranking (moat and margin lead):**
```
long_horizon_total = 3*moat + 2*margin + 2*asset_fit + 1*evidence_strength + 1*time_to_first_revenue + 1*validation_cost
(maximum 60)
```

**Filtering rule:** A case qualifies for the near-term list only if time_to_first_revenue >= 3 AND asset_fit >= 3, unless Aaron forces both. All cases go to long_horizon_total list.

### Business Case Template

```json
{
  "idea_id": "string (lowercase slug)",
  "idea_title": "string",
  "idea_type": "add-on | new-business | other-entry",
  "owner_assets_used": "string (comma-separated)",
  "confidence": "H | M | L",
  "source_quality": "A | B | C | D (of dossier)",
  "sources": [
    {
      "url": "string",
      "fetched_at_ct": "YYYY-MM-DD HH:MM CT",
      "source_quality": "A | B | C | D",
      "confidence": "H | M | L",
      "claim": "string"
    }
  ],
  "unverified": ["claim1", "claim2"],
  "mom_test": {
    "past_spend": true | false,
    "costly_workaround": true | false,
    "compliance_bottleneck": true | false,
    "counts": 0-3
  },
  "icp": "string (1-2 sentences: who is the customer)",
  "wedge": "string (narrow entry point)",
  "offer": "string (what is sold or delivered)",
  "pricing_hypothesis": "string (price, unit, basis)",
  "scripted_unit_economics": "string (delivery model, cost drivers, labor, overhead per unit)",
  "unit_economics": {
    "price": 0.00,
    "cogs_or_delivery_cost": 0.00,
    "contribution_per_unit": 0.00,
    "contribution_margin_pct": 0.00,
    "cac": 0.00,
    "ltv": 0.00,
    "ltv_cac": 0.00,
    "payback_months": 0.00,
    "time_to_first_revenue_days": 0,
    "monthly_fixed_cost": 0.00,
    "break_even_units_per_month": 0,
    "sensitivity": []
  },
  "scores": {
    "time_to_first_revenue": 0-5,
    "asset_fit": 0-5,
    "evidence_strength": 0-5,
    "margin": 0-5,
    "validation_cost": 0-5,
    "moat": 0-5
  },
  "gwss": {
    "scalability": 0-10,
    "margin_cashflow_quality": 0-10,
    "owner_independence": 0-10,
    "durability": 0-10,
    "moat_strength": 0-10,
    "capital_efficiency": 0-10,
    "transferability_exit": 0-10,
    "resilience": 0-10,
    "gwss_total": 0-80,
    "gwss_weighted": 0-10
  },
  "near_term_total": 0-60,
  "long_horizon_total": 0-60,
  "validation_90d": {
    "test": "string (what will be tested)",
    "cost_usd_estimate": 0,
    "success_threshold": "string (quantified)",
    "kill_threshold": "string (quantified)",
    "owner_bot": "growth-architect | seo-improver | code-cheese | e7-client-growth | govcon-capture"
  },
  "verdict": "PENDING_REDTEAM",
  "counter_evidence": null,
  "residual_risks": [],
  "re_review_count": 0,
  "re_review_cap": 2
}
```

## Credits

_Drafted new. Ideas credited: Jakeschincariol/seed-skill seed-model (MIT, fde88957238bd3bc28e80e1fe0b252a64507b108); EveryInc/charlie-cfo-skill (MIT, 429f61bc0eb728cbc88db22cb1b1b1be6f21cafb). Adjacent, not a replacement: financial-model-architect. GWSS pass folded in Dec 2026 from Aaron's Multi-Gen. Wealth GPT import. No wording copied._
