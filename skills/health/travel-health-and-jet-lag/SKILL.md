---
name: travel-health-and-jet-lag
description: "Use when the person has a trip coming or is back from one and asks about jet lag, sleep and light timing, training or eating away from home, a long flight or drive, health notices for a country, or what to pack and ask a clinician about before travel. Builds a clock table in local time and checks current official travel notices. Not for symptoms after a trip."
example-prompt: "I fly Denver to London Friday and have a meeting Saturday at 2 PM local. Help me beat the jet lag."
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: health
  adjacent-skills: environment-day-check
  last-reviewed: "2026-12-21"
---

# Travel health and jet lag

Outcome: one small table the person can follow on the phone, in the local clock of each place.

## Ask only what changes the plan

Flight departure and arrival times, usual bedtime and wake time, how many days away, and the one moment that matters (the meeting, the race). Without flight times, build the plan around the meeting and mark the lines that depend on them. Do not wait for an answer to give a first plan.

## Direction and size first

1. Work out the time difference for the actual date with a tool, not from memory: summer time starts on different dates in different countries. `python3 -c "from zoneinfo import ZoneInfo as Z;from datetime import datetime as D;t=D(2027,1,8,14,tzinfo=Z('Europe/London'));print(t.astimezone(Z('America/Chicago')))"`
2. Say what the key moment is on the body's clock ("2 PM there is 8 AM to you").
3. East: the clock must move earlier. West: later. More than about 8 hours: moving the other way round may be easier; take that from the source.
4. Two days away or less: staying on home time can beat shifting. Say so.

## The levers, in this order

1. **Light.** The strongest. The time to seek it and the time to avoid it depend on when the body's low point is (roughly 2 to 3 hours before the usual wake time). Before the low point light moves the clock later, after it earlier. So after a big eastward jump, early morning light at the destination can push the wrong way: give clock times, not "get morning light".
2. **Sleep shift before leaving:** a little earlier (east) or later (west) each day, only if the days allow it. Count the nights that are left from today; never plan a night that has passed.
3. **Naps:** short and early, away from the key moment. **Caffeine:** in the local morning; stop well before local bedtime.
4. **Meals and movement** on local time. Weak evidence; say so.

Melatonin and any sleep aid are not part of the plan. If the person asks, that is its own evidence answer with tier, label facts, interactions with what they take, and the pharmacist. When it is not asked, one line at most: "Melatonin has trial evidence; ask me if you want that checked against what you take."

## The table

| Day | Local clock | Do |
|---|---|---|

One line for each action: bed, up, light on, light off, nap, last coffee. Six to twelve lines in all. After the table: what to do if a night goes badly, and "do not drive when short of sleep".

## Trip checks

- `environment-day-check` `daycheck.py travel --country "<name>"` for current CDC notices, then the CDC destination page for vaccines. That talk belongs to a clinician or travel clinic 4 to 6 weeks ahead.
- Medicines: carry-on, original containers, enough for delays, a copy of the prescription. Some countries ban common medicines: the embassy page decides. Timing of a prescribed medicine across time zones is a question for the pharmacist.
- Long flight: stand up and walk now and then. A clot before, recent surgery, pregnancy or cancer treatment: ask a clinician before flying.
- One swollen or painful leg, chest pain or trouble breathing during or after a trip: emergency care, not a plan. Fever after a trip abroad: a clinician the same day, naming the country.
- Training away: the approved plan's travel version, nothing new.

## Check

Each clock time says which city; the direction is right; every date is in the future; no sleep aid was pushed; light advice matches the direction; sources carry today's date.
