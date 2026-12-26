---
name: home-health-measurement
description: "Use when the person measures something at home and asks how to do it right, which reading to trust, why two readings differ, or how many days they need: blood pressure, resting heart rate, weight, waist, temperature, grip or walking speed. Gives the technique, a short measuring schedule, the average with its spread, and the reading that needs a clinician. Not for lab reports or for changing a medicine."
example-prompt: "My cuff says 142/88 tonight and 128/80 yesterday. Which one is real?"
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: health
  adjacent-skills: longevity-priority-ranker
  last-reviewed: "2026-12-21"
---

# Home health measurement

Outcome: a number worth acting on, and a clear line for when to call someone.

## First: is it a danger reading?

Before technique, compare the reading with the urgent line in the heart sheet. Any danger sign (chest pain, trouble breathing, weakness, numbness, trouble seeing or speaking) goes to the crisis rule and nothing else. A very high blood pressure reading without symptoms: repeat after a minute, then the clinician the same day if it stays.

## Technique card

Look up the current page of a named body for the exact rule and cite it. What to cover:

| Measure | Same every time | Usual mistakes |
|---|---|---|
| Blood pressure | seated and quiet 5 minutes, back and feet supported, bare upper arm at heart level, right cuff size, two readings one minute apart | talking, coffee, smoking or exercise in the last 30 minutes, full bladder, wrist device, cuff over a sleeve |
| Resting heart rate | same time, before getting up or after sitting quietly | after coffee, a bad night, illness; mixing watch and finger count |
| Weight | morning, after the toilet, before food, same scale and floor | judging one day; salt, travel and hard training move water |
| Waist | standing, tape level just above the hip bones, after breathing out | pulling tight, changing the spot |
| Temperature | same site, same device | hot drink, just after exercise |
| Grip, walking speed | same device, hand, distance and shoes; best of the same number of tries | comparing with a table from another device |

A blood pressure device should be a validated upper-arm model. Say what to look for and where the independent list is (validatebp.org); name no brand to buy.

## How many readings

- Two readings that differ are both real. Neither one is "the" number: the average over days is.
- Blood pressure: two in the morning and two in the evening for 7 days is a common schedule; take the current one from the source. Write each reading down with the time, also the ones that look wrong.
- Weight: a 7-day average against the last 7-day average. Resting heart rate: the same.
- His own spread comes from his own repeats. No repeats yet: say "your normal swing is not known yet" and invent none.

Compute averages only with the tested script (`body-and-wearable-trends` or `longevity-calculators`), label them "computed from your log" and give the number of readings. Never average in your head.

## What to say about the result

1. Where the average falls, in the words of the newest guideline, with its date. A category is not a diagnosis; a clinician makes that.
2. What the number cannot tell: one evening, one arm, one device.
3. When to call, with the exact line from the source.
4. Next step: start the week of readings, or send the finished list to the clinician.

Never work out from a medicine what the person has ("you take X, so you have Y"). Never suggest a changed, skipped or doubled dose because of a home reading.

## Check

Technique sourced today; units shown; every reading the person gave is in the list; danger line present; no diagnosis word.
