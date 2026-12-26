---
name: home-product-recall-lookup
description: Checks official U.S. sources for a home product or vehicle, covering CPSC recalls, NHTSA recalls and complaints, ENERGY STAR listings and the National Weather Service work forecast, and finds the right manual and part. Use when asked if a product or car is safe or recalled, how a model is rated, which part fits, or which day suits outdoor work.
example-prompt: I have Kidde TruSense smoke alarms, model 2040-DSR. Are they safe to keep?
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-photo-nameplate-reader
  last-reviewed: "2026-12-21"
---

# Home product and recall lookup

Outcome: a dated answer from the official record, or a plain "not checked". Never a recall, a rating or a forecast from memory.

## The tool
`scripts/lookup.py` in this skill's folder. Python 3 only, no key, read-only.

```
python3 -I scripts/lookup.py recall "<brand or product words>" [--since YYYY-MM-DD]
python3 -I scripts/lookup.py vehicle <year> <make> <model> [--complaints]
python3 -I scripts/lookup.py weather "<city>" "<state>" --low-f N --high-f N --hours N --after-low-f N --after-hours 48
python3 -I scripts/lookup.py energystar {heat-pump,furnace,water-heater,dehumidifier,bath-fan,thermostat} "<brand or model>"
```

- Pass a brand, a product type or a model. Never a name, address, VIN, phone or serial number; the tool refuses most of these.
- `LOOKUP FAILED` (exit 3) means **not checked**. Say so and give the official page: cpsc.gov/Recalls, nhtsa.gov/recalls, weather.gov.

## Recall answers
1. Search the brand and series, then the product type if nothing is found. Many notices name a series and not the exact model.
2. Match the notice line by line with the unit: model, date code, marks, where sold. Ask for the back-label photo if one is missing.
3. Say which it is: **covered**, **not covered by this notice**, or **cannot tell yet, because...**. "No match" is never "safe".
4. Give the date of the notice, the remedy, the contact in the notice and the link.
5. Interim safety. A recalled **alarm** stays up until the replacement is in the owner's hand. A recalled item that can burn, shock or leak is switched off and unplugged, unless the notice says otherwise.
6. For alarms, also read the manufacture date: a smoke alarm past ten years is replaced whatever the recall says (NFPA).

Vehicles: the list shows campaigns for that model. Only the owner's own VIN, typed at nhtsa.gov/recalls, shows what is open. Complaints are unproven reports.

## Weather for outdoor work
Take temperature, rain and dew limits from the label of the actual product, pass them in, and name the label. Give the best day, the working hours and what cancels it. Check the night after too: many coatings fail on the first cold or wet night. Past three days is a guess, so check again the day before.

## Manuals and parts
- Order: maker's manual for the full model number, then the maker's part list, then the parts seller. The model comes from the plate, not the badge.
- A part "fits" only if the maker or parts list names that full model. Otherwise write "not confirmed".
- Record superseded part numbers. Skip look-alikes for breakers, gas parts, relief valves and alarms: use the type listed on the equipment.

## Check
Each fact shows its source and today's date. A failed lookup is reported. `python3 -I scripts/test_lookup.py` passes after any change to the script.
