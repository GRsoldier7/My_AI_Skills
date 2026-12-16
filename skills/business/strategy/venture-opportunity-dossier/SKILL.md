---
name: venture-opportunity-dossier
description: >-
  Use when gathering evidence for an add-on to the owner's SDVOSB/VOSB firm, a new business,
  or another entry, and writing a one-page cited dossier. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: strategy
  last-reviewed: "2026-12-13"
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

# Venture Opportunity Dossier

## Guardrails

- Gather sources from free channels only: SEC EDGAR, SAM.gov, USAspending, public job boards, public forums, first-party reviews, official filings, and reputable journalism.
- Paid tools (Clay, Apify, xAI/X search API) are OFF unless Aaron says yes. Free sources first: SEC EDGAR, SAM.gov, USAspending, public job boards, public forums, first-party reviews.
- Apply mom_test signals: count only past_spend, costly_workaround, and compliance_bottleneck. Drop ideas with no counts signal.
- Do not invent unit_economics, scores, or verdict. Architect and red-team own those.
- Never send, post, or contact anyone without Aaron's per-action yes.
- When Aaron asks for more depth, his request outranks any token or lookup cap set by another bot: research until the picture is solid, then report the actual measured token use and how far it went past the cap.

## Workflow

1. Record idea_id (lowercase slug) and idea_title.
2. Classify idea_type as add-on, new-business, or other-entry.
3. Identify owner_assets_used (which of the owner's SDVOSB/VOSB, AI/automation, SEO, or related assets apply).
3a. Run the niche screens below (folded in Dec 2026 from the wealth-architect import): score pain_depth, the 5 mining layers, and nobody_looking; record them in the dossier.
4. Search free public sources only: SEC filings, government contracting databases, public job posts, forum discussions, official reviews. Run fresh web lookups every time; files already on hand are a starting point, not the evidence base.
4a. For every rule, deadline or program, open the primary document (Federal Register text, agency notice or PDF, statute, state board page) and quote the operative date, scope and any estimate tables from it; secondary write-ups get dates and scope wrong. Check its current status (delayed, vacated, enjoined, repealed, replaced) before relying on it, because deadlines move often.
4b. Before ranking an idea, check who already covers it: paid tools, platforms that bundle it, free government or association tools, and the kill log of earlier ideas. An idea with a free or cheap substitute is a wrapper; rank it down or drop it.
4c. Tag each source as read in full or search snippet only, and keep snippet-only claims out of the headline numbers.
5. For each source, record: url, fetched_at_ct (America/Chicago), source_quality (A | B | C | D per rubric below), confidence (H | M | L), and the specific claim or signal.
6. Add each source to sources[] array.
7. Identify mom_test signals in sources: has anyone paid for a workaround, is there a costly compliance gap, or past customer spend? Add counts to mom_test object.
8. Collect claims with no source citation or unverifiable detail into unverified[] array; do not delete them yet.
9. Triangulate X/social signals only if corroborated by A/B sources; tag as source_quality C.
10. Write one-page dossier using the template below. Use the exact identifiers mom_test, sources, source_quality, confidence, fetched_at_ct, and unverified (not synonyms).
11. Do not compute unit_economics, scores, or verdict; do not apply the rubric formula. Note preliminary evidence_strength observation only if sources support it (e.g., "strong A/B citation cluster" or "mostly anecdotal").
12. Hand off to venture-architect for business-case-unit-economics.

## Niche screens

- **5-Layer Niche Mining:** (1) Market Entity — name the WHO (a group, not a problem); (2) Pain Depth — rate 1-10, only pursue 7+ (revenue blocker, compliance pain, high financial/operational impact, mission-critical); (3) Purchasing Power — money, urgent pain, clear decision-makers; (4) Market Inefficiencies — complaints, outdated solutions, manual processes, fragmentation; (5) Leverage Pattern Fit — productizable, repeatable, team/automation-scalable, stable 5-20 years, owner-independent possible. A niche passes only if it clears all five layers.
- **Boring Business Advantage:** unglamorous, low-tech, reliability-over-hype niches with recurring demand usually have money; do not discount them for trendiness.
- **"Nobody Is Looking Here" checklist:** low marketing sophistication, bad competitor websites, poor customer experience, fragmented providers, high search volume with terrible service, high-friction processes, untapped automation, no brand differentiation, old-school operators, complaint-filled forums, underserved regions, offerings too broad, outdated processes, every competitor looks the same. 7+ hits = wealth-potential.

## Output

### Source Quality Rubric

| Rating | Definition |
|--------|-----------|
| A | Primary official filing, award, job post, or first-party review on the source site |
| B | Reputable journalism or official statistics |
| C | Forum/social triangulated with A or B source |
| D | Unverified, single noisy source, or promotional |

### One-Page Dossier Template

```markdown
# Dossier: [idea_title]

**idea_id:** [idea_id]
**idea_type:** [add-on | new-business | other-entry]
**owner_assets_used:** [comma-separated list of the owner's relevant assets or tools]

## Opportunity Summary

[One paragraph: What is the core wedge or entry point?]

## mom_test

- **past_spend (Y/N):** [Has a customer or prospect paid for a workaround?]
- **costly_workaround (Y/N):** [Is there an ongoing workaround with material time or cost friction?]
- **compliance_bottleneck (Y/N):** [Does a regulatory or compliance gap create urgency?]
- **counts:** [0-3: how many of the above are present and cited]
- If counts is 0, say so and do not recommend a handoff to the architect.

## sources

| url | fetched_at_ct | source_quality | confidence | claim |
|-----|---------------|----------------|------------|-------|
| [url] | [YYYY-MM-DD HH:MM CT] | [A-D] | [H/M/L] | [specific, citable claim] |

## unverified

- [claim without source]
- [claim needing triangulation]

## niche_screen

- **pain_depth:** [1-10; only 7+ proceeds]
- **mining_layers_passed:** [1-5, with the failed layer named]
- **nobody_looking_hits:** [0-20; 7+ = wealth-potential]

## Preliminary Evidence Assessment

[One sentence only: e.g., "Strong A/B citation cluster supports market demand" or "Mostly anecdotal; needs primary validation."]

## Recommended Next Step

[One line: Ready for architect case build / Needs additional sourcing / Kill]
```

## Credits

_Drafted new. Ideas credited: Rob Fitzpatrick, The Mom Test (past spend and workarounds count; wishes do not); emotixco/claude-skills-founder user-interviews (MIT, ea6864c05c2f4a3666b9d6c14c550b20f35a04c9); Jakeschincariol/seed-skill seed-scout (MIT, fde88957238bd3bc28e80e1fe0b252a64507b108). Niche screens folded in Dec 2026 from Aaron's Multi-Gen. Wealth GPT import (5-layer mining, boring-business, nobody-looking checklist). No wording copied._
