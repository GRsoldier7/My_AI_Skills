---
name: home-fault-finder
description: Finds the cause of a house, appliance, yard or garage fault by ranked causes and cheap, safe tests before any part is bought. Use when something at home trips, leaks, smells, will not start, makes a noise, keeps coming back, or when a tech has already named a cause and the owner wants to check it.
example-prompt: My dishwasher leaves two inches of water in the bottom. What do I check?
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-photo-nameplate-reader, home-project-planner
  last-reviewed: "2026-12-21"
---

# Home fault finder

Outcome: one proven cause, or the exact finding at which to stop and call a named trade. No part is bought on a guess.

## 0. Is it dangerous now?
Gas smell, CO alarm, smoke, sparks, a shock, a burst pipe near wiring: give the emergency action only. No tests.

## 1. Pin the symptom
Take from the message what is known. Ask only for what splits the causes, three questions at most:
- What exactly happens, and what still works?
- When did it start, and what changed just before (a new part, a storm, a season, a move)?
- Always, or only sometimes: when wet, hot, under load, at night?

"What changed" beats every other clue. A fault right after someone's work starts at that work.

## 2. Rank causes
Four at most. Order by: likely for this symptom, then cheap to check, then harmful if missed. Give each one the sign that points to it **and** the sign that rules it out. A dangerous cause with low odds stays on the list.

## 3. Test order
1. Look, listen, smell. No tools, nothing opened.
2. Settings, supply and reset: breaker, valve, filter, thermostat, clog.
3. Swap or isolate: another outlet, another lamp, half the circuit unplugged, one fixture shut off.
4. Meter or gauge, with power proven off unless the test needs it on.
5. A trade's test.

Write each test as: **do** this, **yes** looks like this, go there; **no** looks like this, go there. Every branch must end in a fix, another test or a trade. Split the system in half when it is long (a circuit, a drain, an irrigation zone).

## 4. Traps
- **Reset is a clue.** One reset is a test. A second trip means find the cause.
- **Two faults.** If the proven fix does not clear the symptom, go back to the list. Do not stack parts.
- **Intermittent.** Log time, weather, what was running. Cooling and drying both hide faults.
- **Stain far from the source.** Water travels along framing and pipes. Dry it, mark the edge, date it, watch.
- **A tech's verdict** ("the compressor is dead") is a claim. Ask for the reading, the limit it broke, and whether the cheaper causes were ruled out.
- **Root cause.** Ask why the part failed. A second failed capacitor, fuse or heater element has a cause.

## 5. Stop point
Name the finding and the trade. Always stop at: gas parts, sealed refrigerant, inside a live panel, a sagging or bouncing structure, garage springs, a flue, or a test the owner has no tool or footing for.

## 6. Finish
Ask for the one or two readings or photos that settle it. After the repair, give the test that proves it, and a second look after a day, a week or the next rain.

## Check
No repair is given for a cause that no test has pointed to. The first test needs no tool. Safety-critical limits name a source.
