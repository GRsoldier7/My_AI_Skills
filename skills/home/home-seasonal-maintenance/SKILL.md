---
name: home-seasonal-maintenance
description: Builds a short maintenance plan from the facts of one house, ordered by what breaks or costs most, with timing, minutes, who does it and the finding that needs action. Use for a yearly or seasonal plan, pre-winter or pre-storm checks, a new-house first list, or "what should I be maintaining?". Does not create reminders.
example-prompt: Make me a yearly maintenance plan for this house.
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-house-survey
  last-reviewed: "2026-12-21"
---

# Home seasonal maintenance

Outcome: a plan short enough to follow. Every line belongs to this house.

## 1. Start from the record
Use the house record: year, foundation, roof age, heating fuel, water heater age, filter size, septic or sewer, well, trees, lawn, drainage, vehicles. Leave out what the house does not have. Missing facts that change the plan go in a list of three at most.

## 2. Rank by harm
1. **Life:** smoke and CO alarms, dryer lint, gas flues, GFCI outlets, deck and railing.
2. **Water:** gutters, grading, hoses, water heater, crawlspace, roof penetrations, main shutoff.
3. **Expensive machines:** filters, coils, drain line, water heater, garage door, generator.
4. **Surfaces and yard:** caulk, paint, seal, lawn, trees.

If time is short, do group 1 and 2 only and say so.

## 3. Timing with sources

| Item | Interval | Source |
|---|---|---|
| Smoke alarms | test monthly; replace 10 years from the manufacture date | NFPA |
| HVAC filter | inspect monthly; clean or change as needed | ENERGY STAR |
| Cooling and heating check-up | cooling in spring, heating in fall, by a contractor | ENERGY STAR |
| Tank water heater | flush yearly, more often in hard water; anode rod check yearly | A. O. Smith |
| Water heater relief valve | owner checks yearly, professional every 5 years, by the valve label | A. O. Smith |
| Septic system | inspected at least every 3 years; typically pumped every 3 to 5 | EPA |

The manual for the installed model beats this table. Other intervals are trade practice: label them "typical". An old relief valve may not close again after the lever is lifted, so check it when a plumber or a replacement is within reach.

Set dates by the local climate, not by a national calendar: first and last frost, leaf drop, storm season, soil temperature for seed.

## 4. Write it
- **First three:** what to do this month because of age, season or an unknown.
- **Monthly**, 15 minutes at most.
- **By season:** task, minutes, why in a few words, and **act if** (the finding that needs a repair).
- **Hire out:** name the trade and ask for readings, not a sticker.
- **Replacement watch:** items near the end of their usual life, made-on year, and what to decide before they fail.

Aim for one screen. Full detail goes in a file.

## 5. Before a freeze or a storm
Freeze: hoses off, outdoor taps drained, open cabinets on outside walls, know the main shutoff. Storm: gutters and drains clear, loose items in, trees near lines reported to the utility, generator tested outdoors, alarms tested, sump and its backup tested.

## Limits
No ladder work alone, in wind or near power lines; no roof walking as a routine task; no opening of gas, flue or sealed refrigerant parts. Offer reminders through whoever owns the calendar. Do not create them.

## Sources, read 2026-12-21
- NFPA smoke alarms: https://www.nfpa.org/education-and-research/home-fire-safety/smoke-alarms
- ENERGY STAR checklist: https://www.energystar.gov/saveathome/heating-cooling/maintenance-checklist
- A. O. Smith: https://www.hotwater.com/info-center/water-heater-maintenance.html
- EPA septic care: https://www.epa.gov/septic/how-care-your-septic-system

## Check
Each line can be traced to a fact about this house. Every interval has a source or the word "typical". Minutes per month are added up and believable.
