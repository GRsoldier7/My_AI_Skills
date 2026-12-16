---
name: venture-pipeline
description: >-
  Use when running the end-to-end venture path: scout dossier, architect case,
  red-team verdict, chief-of-staff decision brief, validation tests, results
  update, and kill-log entry. Drafts only.
metadata:
  version: "1.0.1"
  domain-category: strategy
  last-reviewed: "2026-12-15"
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

# Venture Pipeline

## Guardrails

- Manage the full handoff chain: venture-opportunity-dossier -> business-case-unit-economics -> thesis-red-team -> chief-of-staff decision brief -> validation tests -> results and kill-log updates.
- Chief-of-staff writes the decision brief and routes to Aaron only. Aaron approves or rejects each validation spend and test.
- Validation tests are executed by owner_bot (growth-architect, seo-improver, code-cheese, e7-client-growth, govcon-capture) only after Aaron approval.
- Kill-log entries are appended by chief-of-staff after a BLOCK verdict, failed test, or Aaron kill decision. No new routines or outreach without Aaron's per-action yes.
- A killed idea_id is not re-researched until do_not_reresearch_until date unless Aaron reopens it.
- Never send, post, or contact anyone without Aaron's per-action yes.

## Where this fits

The daily idea sessions follow `/data/OpenBot/Shared/agent-os/runs/venture-pipeline/SESSION-PROTOCOL.md`, with its own scoring and its own ledger (`ideas.jsonl`). In a session, that file wins. Use this skill for one idea that goes to a full dossier, case, verdict and 90-day test. Make an output folder on first use if it is missing.

## Workflow

1. **Scout Phase:** Venture-opportunity-dossier produces a dossier JSON with sources[] and mom_test signals. Output: dossier stored in /data/OpenBot/Shared/agent-os/runs/venture-pipeline/dossiers/[idea_id].json.

2. **Architect Phase:** Venture-architect receives dossier, runs the unit_economics script, builds case JSON with ICP, wedge, offer, pricing, unit_economics, scores, near_term_total, long_horizon_total, and validation_90d. Output: case stored in /data/OpenBot/Shared/agent-os/runs/venture-pipeline/cases/[idea_id].json.

3. **Red-Team Phase:** Thesis-red-team independently researches counter-evidence on five vectors, issues verdict (PASS | FIX | BLOCK), and lists residual_risks. Output: verdict JSON stored in /data/OpenBot/Shared/agent-os/runs/venture-pipeline/verdicts/[idea_id].json.
   - If FIX: architect revises and re-submits; red-team re-reviews (increment re_review_count).
   - After 2 FIX loops, BLOCK unless Aaron overrides.
   - If BLOCK or unfixed FIX: proceed to kill-log step 8 below.

4. **Chief-of-Staff Decision Brief:** Chief-of-staff reads case, verdict, and residual_risks; writes decision brief summarizing verdict, scores, both ranking totals, residual_risks, asked decision, and next test or kill recommendation. Output: brief stored in /data/OpenBot/Shared/agent-os/runs/venture-pipeline/decision-briefs/[idea_id].json. Chief-of-staff routes to Aaron for approval.

5. **Aaron Approval Gate:** Aaron reviews decision brief. Decision: approve validation test with $X budget, reject and kill, or request revisions. Chief-of-staff logs Aaron's decision in the case JSON (new field approval_decision_at_ct and approval_decision).

6. **Validation Test Execution:** If approved, chief-of-staff attaches a 30/60/90 launch roadmap (folded in Dec 2026 from the wealth-architect import): days 1-30 validate and pre-sell with the leanest test that fits nights/weekends hours; days 31-60 systemize what worked (SOPs, one automated pipeline, one delegated-or-productized delivery); days 61-90 scale the validated channel and capture transferability gaps (undocumented process, single-customer dependence, founder-only delivery). owner_bot (via chief-of-staff scheduling) runs the 90-day test defined in validation_90d.
   - **Transferability go/no-go (long-horizon only):** before ranking a case high on long_horizon_total, check documented SOPs, delegatable delivery, clean financials, revenue stability (no single dominant customer), entity-level brand. Two or more fails = flag `transferability_gap` in the case JSON and cap the long-horizon rank at 5. Owner logs test start, daily progress, and test end with results JSON (actual_cost_usd, test_days, success_threshold_met: Y/N, results_summary, kill_recommend: Y/N). Output: results stored in /data/OpenBot/Shared/agent-os/runs/venture-pipeline/test-results/[idea_id].json.

7. **Results Update & Score Revision:** Chief-of-staff reads test results. If test succeeded and kill_recommend is N: architect and red-team jointly revise scores (time_to_first_revenue, margin, evidence_strength, moat, validation_cost, asset_fit if delivery changed) based on actual data. Update near_term_total and long_horizon_total; re-rank near-term and long-horizon lists. If test failed or kill_recommend is Y: proceed to kill-log step 8.

8. **Kill-Log Entry:** Chief-of-staff appends a JSONL line to /data/OpenBot/Shared/agent-os/runs/venture-pipeline/kill-log.jsonl with: ts, idea_id, idea_title, reason (BLOCK verdict, failed test, Aaron decision, budget overrun), verdict, killed_by (scout | architect | redteam | test-owner | aaron), evidence_urls (array of source URLs or test result URLs), do_not_reresearch_until (date, default 90 days from kill date). No new routines; no outreach. Example line provided below.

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

**Formula for near-term ranking:**
```
near_term_total = 3*time_to_first_revenue + 3*asset_fit + 2*evidence_strength + 2*margin + 1*validation_cost + 1*moat
(maximum 60; qualifies only if time_to_first_revenue >= 3 AND asset_fit >= 3)
```

**Formula for long-horizon ranking:**
```
long_horizon_total = 3*moat + 2*margin + 2*asset_fit + 1*evidence_strength + 1*time_to_first_revenue + 1*validation_cost
(maximum 60; all cases included)
```

### Decision Brief Template

```json
{
  "idea_id": "string",
  "idea_title": "string",
  "idea_type": "add-on | new-business | other-entry",
  "owner_assets_used": "string",
  "confidence": "H | M | L",
  "verdict": "PASS | BLOCK | UNFIXED_FIX (from red-team)",
  "counter_evidence": {},
  "unverified": [],
  "scores": {
    "time_to_first_revenue": 0-5,
    "asset_fit": 0-5,
    "evidence_strength": 0-5,
    "margin": 0-5,
    "validation_cost": 0-5,
    "moat": 0-5
  },
  "near_term_total": 0-60,
  "long_horizon_total": 0-60,
  "residual_risks": [
    "string (1st risk)",
    "string (2nd risk)",
    "string (3rd risk)"
  ],
  "validation_90d_summary": {
    "test": "string (what will be tested)",
    "cost_usd_estimate": 0,
    "success_threshold": "string",
    "owner_bot": "string"
  },
  "asked_decision": "Approve $X 90-day test? | Reject and kill? | Request revisions?",
  "cof_recommendation": "string (brief paragraph: proceed, kill, or revise)",
  "decision_brief_issued_at_ct": "YYYY-MM-DD HH:MM CT",
  "cof_name": "string"
}
```

### Kill-Log JSONL Example

```jsonl
{"ts": "2026-11-29T14:32:00-06:00", "idea_id": "example-sdvosb-automation-addon", "idea_title": "Example SDVOSB Automation Add-on", "reason": "BLOCK verdict: example platform-absorption finding (sample only)", "verdict": "BLOCK", "killed_by": "redteam", "evidence_urls": ["https://example.com/example-source"], "do_not_reresearch_until": "2027-02-27"}
```

### Score Update Authority After Test

| Field(s) | May Revise | When | Requires Approval |
|----------|-----------|------|-------------------|
| time_to_first_revenue, margin, evidence_strength, moat, validation_cost | Architect + Red-Team jointly | After test results, before re-rank | Aaron (via CoS) |
| asset_fit | Architect only | If delivery model changed post-test | Aaron (via CoS) |
| near_term_total, long_horizon_total | Chief-of-Staff (recalculates) | After score revisions | None (formula-driven) |
| Ranking lists (near-term, long-horizon) | Chief-of-Staff (re-ranks all active cases) | After each case update | None (rank-driven) |

### Kill-Log Maintenance

- Kill-log path: `/data/OpenBot/Shared/agent-os/runs/venture-pipeline/kill-log.jsonl`
- Whenever you write a kill-log line, print that exact path (including kill-log.jsonl) immediately above the JSONL line.
- Append entry only after a BLOCK verdict, failed 90-day test, or Aaron kill decision.
- do_not_reresearch_until defaults to 90 days from kill date (ts). Override only if Aaron explicitly sets a different date.
- A killed idea_id is not researched again until do_not_reresearch_until has passed, unless Aaron reopens it via chief-of-staff (new field reopened_by_aaron_at_ct in case JSON).
- No new routines or outreach. Chief-of-staff logs only.

## Credits

_Drafted new. Ideas credited: MaxKmet/idea-validation-agents decision-memo (MIT, 3a4c800a3022e73e9997533b603c79b60ee7597a); coreyhaines31/makerskills maker-council (MIT, 402942cc80d7cf8d51b500e431f9177e4b7160bc). 30/60/90 roadmap and transferability checklist folded in Dec 2026 from Aaron's Multi-Gen. Wealth GPT import. No wording copied._
