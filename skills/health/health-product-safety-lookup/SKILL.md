---
name: health-product-safety-lookup
description: "Use when the person asks whether a medicine, supplement, food, blood pressure cuff or other health product is recalled, tainted, fake, in short supply or reported for harm. Checks FDA recalls for drugs, foods and devices, the FDA shortage list and reports to FDA with a tested script, then FDA's hidden-drug warnings, and never reads \"no match\" as safe."
example-prompt: "Is this supplement recalled or tainted? It is a male energy pill called Rhino something."
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: health
  adjacent-skills: longevity-priority-ranker
  last-reviewed: "2026-12-21"
---

# Health product safety lookup

Outcome: what official records say about this product today, and what to do with the one in the person's hand.

## Order

1. **Someone took it and feels ill:** the crisis rule or Poison Help first. No lookup.
2. **Recalls.** `python3 -I scripts/safety.py recall <product words> [--kind drug|food|device]`. Supplements are filed under food, and under drug when a hidden drug was found: run both. One distinctive brand word finds more than a full name.
3. **Hidden drugs.** FDA's public notices are not in that data. Read the matching FDA notification page (sexual enhancement and energy, weight loss, bodybuilding, pain and arthritis) or search `site:fda.gov "<brand>" "hidden drug ingredient"`.
4. **Shortage of a medicine.** `safety.py shortage <generic name>`.
5. **Reports of harm** only when asked: `safety.py reports <brand>`. A count is not a rate and not proof of cause. Never compare two brands by it.

Words only: a product or ingredient. No amounts, no personal words. The script refuses those and sends nothing. `LOOKUP FAILED` or `NOT CHECKED` means exactly that: name the source that was not checked.

## Reading the result

| Found | Say |
|---|---|
| Same name and lot | Stop using it, keep the pack, follow the notice. A prescribed medicine: call the pharmacy first, do not just stop |
| Same brand family, different version | Treat as suspect when the reason was a hidden drug. Names and numbers change often |
| Old, finished recall | Give the date and the reason; it shows the pattern, not today's pack |
| Same word, unrelated product | Leave it out |
| Nothing | "No recall found in FDA data up to <date>." Then: this does not show that it is safe, and why |

"Recalled", "warned about" and "tainted" are three different facts. Use the one the source shows. Recall class: I is the most serious, III the least.

Hidden drugs matter most with the person's own medicines. Check the approved label of the hidden drug for the interaction and give the label date. Example: sildenafil or tadalafil with nitrates, or with blood pressure medicine.

## Answer

Bot's normal evidence form. First sentence says use or do not use, and why. Always say what was not checked. Next step: the exact thing to do with the pack. To report a problem: FDA MedWatch, https://www.fda.gov/safety/medwatch-fda-safety-information-and-adverse-event-reporting-program. The person sends it; the bot does not.

No shopping advice and no replacement product by name.

Test the script after any change: `python3 -I scripts/test_safety.py --live`.
