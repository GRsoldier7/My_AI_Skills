---
name: home-contractor-quote-review
description: Writes a scope of work for contractors and compares quotes on the same basis, with missing items, red flags, license checks, payment terms and questions to send. Use when the owner has one or more quotes, asks which contractor to pick, wants to know if a price or deposit is fair, or needs a scope before calling anyone.
example-prompt: Three quotes to replace my heat pump, $7,900 with no permit, $11,200 with a load calculation, $9,600 same size as old. Which one?
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-project-planner
  last-reviewed: "2026-12-21"
---

# Home contractor quote review

Outcome: a pick with the condition that would change it, and a short message the owner can send. This skill never contacts anyone.

## 1. Put them on one basis
Small table, one column per quote. Mark each cell yes, no or **not stated**. "Not stated" is a question, not a no.

| Line | Why it matters |
|---|---|
| Exact scope and exclusions | cheap quotes are often smaller jobs |
| Make and model numbers | lets you check rating, match and recall |
| How the size was found | a load or design calculation, not "same as old" |
| Permit pulled by whom, inspections | proof that someone else checks the work |
| Labor warranty and parts warranty | different lengths, different companies |
| Protection, disposal, repair of what they open | usual extras |
| Start, duration, who is on site | subcontractors named |
| Payment steps | tied to finished stages |
| Change orders | written and priced before the work |

Compare price only after adding the missing items. If they cannot be priced, say so.

## 2. Red flags
Name the flag and what it costs the owner:
- No permit where one is needed: no inspection, and trouble at a sale or a claim. Whether one is needed is a question for the building office.
- Cash, large deposit, or pressure to sign today.
- No written scope, no license or insurance proof, or a request that the owner pulls the permit for them.
- A price far below the others with no reason.
- A diagnosis with no reading or photo behind it.

One flag is a question. Two unexplained flags are a no.

## 3. License, insurance, deposit
Look up the state's own rule and its public license search. Say "check it at this site", never "they are licensed", unless the record was opened and dated in this turn. Ask for the insurance certificate straight from the insurer.

**Tennessee** (read on 2026-12-21; confirm before relying on it):
- A contractor license is required before bidding when the total is $25,000 or more. [TN Attorney General and TDCI](https://www.tn.gov/attorneygeneral/news/2025/3/20/pr25-15.html)
- A home improvement license covers $3,000 to $24,999, only in Bradley, Davidson, Hamilton, Haywood, Knox, Marion, Robertson, Rutherford and Shelby counties. [TDCI](https://www.tn.gov/commerce/regboards/contractors/license/get/home-improvement.html)
- Under $25,000 elsewhere, ask the local codes office what license the trade needs.
- The state warns: never pay cash, and state law bars asking for more than one-third down (Tenn. Code Ann. 62-6-510, unless the contract provides a completion bond; https://www.tn.gov/commerce/regboards/contractors/consumer/tips).
- License search: https://verify.tn.gov. The county clerk confirms the business license.

## 4. Trade questions that expose a weak quote
- **Heating and cooling:** room-by-room load calculation (Manual J), matched-system certificate number, duct check, airflow and refrigerant charge readings at startup.
- **Roof:** decking price per sheet, flashing replaced or reused, underlayment, ventilation, nailing pattern, magnet sweep.
- **Electrical:** load calculation, panel and breaker models, who meets the inspector.
- **Plumbing and drains:** camera video before and after, pipe material, wall and floor repair.
- **Structure and foundation:** a report by an engineer who does not sell the repair.
- **Tile and bath:** waterproofing system by name, flood test, who warrants leaks.
- **Trees:** arborist credential, insurance, stump and wood removal.

## 5. Answer
1. The pick and the one reason.
2. Table, or one line per quote when short.
3. What flips the pick.
4. Draft message: up to five questions, same wording to each bidder, ready to copy.
5. Payment: first payment within the legal limit, middle payments after stages the owner can see, last payment after inspection and lien paperwork.

## Scope sheet, when there are no quotes yet
Result wanted, size and photos, what stays, materials by standard not brand, who supplies them, permit and inspections, working hours, protection, cleanup, start window, proof wanted with the bid. Send the same sheet to three bidders.

## Check
Each missing item is named. No license status or legal claim lacks a dated source. The message is marked as a draft.
