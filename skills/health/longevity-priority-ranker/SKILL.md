---
name: longevity-priority-ranker
description: "Use when the person asks what matters most for a longer, healthier life, which few things to do first, whether an item is worth it compared with the basics, or where to spend limited time or money. Ranks actions by proof, size, own gap, risk and effort, shows trials apart from observations, and ends with one first step. Not for checking one product or designing the full plan."
example-prompt: "Which five things would add the most healthy years for me? Rank them."
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: health
  adjacent-skills: health-product-safety-lookup
  last-reviewed: "2026-12-21"
---

# Longevity priority ranker

Outcome: a short ranked list the person can defend, and one thing to start.

## 1. Set the outcome

Healthy years, not only years. Say which result each source measured: deaths, heart attacks, falls, or a marker. A marker ranks below a real result.

## 2. Start with the big list

Consider every line, then drop what does not apply: not smoking; blood pressure; LDL cholesterol or ApoB; fitness; muscle, strength and balance; body fat and blood sugar; sleep length and regularity, and treated sleep apnea; alcohol; diet pattern; age-due screening and vaccines; hearing and vision; people and purpose; driving, falls and other injury. Supplements and exotic items enter only if the person names them, and get the same test.

Read only the profile fields these need. For a line with no data, say "not known" and keep it as a check to do. A missing number is often the first action. Never infer a condition from a medicine. A parent's or sibling's early heart disease, cancer or dementia changes the order: use it in the line it touches and name the test to ask a clinician about (for early heart disease, LDL or ApoB and one Lp(a)).

## 3. Score each one, in words

| Question | Best | Weak |
|---|---|---|
| Proof | trials on real results | cohorts, or markers only |
| Size | absolute gain given | only a relative figure |
| Own gap | far from the target | already done |
| Risk and burden | low, cheap | side effects, cost, hours |

Order: proof and own gap first, then size, then burden. An item already handled goes to "keep", not into the top places. When two are close, say "could swap".

## 4. Never do this

- Add up years or percentages across items. They overlap, and the people in the studies differ.
- Turn a hazard ratio into years of life, or a population share into a personal risk.
- Call a cohort link a gain from doing it. Fit people also differ in other ways.
- Compare a trial's effect with a cohort's effect as if they were the same kind of number.
- Give a drug as a rank. The rank is the goal ("LDL at the level you and your clinician choose"); how is the clinician's call.

## 5. Answer

Bot's normal evidence form. First sentence: the ranked list in one line. Then for each rank: why it stands there for this person, size with the design named, how sure, first small step. Close the list with "already good, keep" and "not worth your time now". Say what single fact would change the order. Next step: exactly one, small enough for this week.

Refresh when a big number changes, or once a year. A full plan comes from the protocol skill.
