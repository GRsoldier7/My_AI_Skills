---
name: environment-day-check
description: "Use when the person asks whether to train, run, work or take the family outside today given air quality, smoke, heat, cold, storms or sun, or asks about current health notices for a country. Reads the live air index by hour, forecast, weather alerts and CDC travel notices with a tested script, and turns them into go, change or move inside. Not for symptoms or for long-term exposure at home."
example-prompt: "Air quality is orange today. Should I run outside?"
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: health
  adjacent-skills: travel-health-and-jet-lag
  last-reviewed: "2026-12-21"
---

# Environment day check

Outcome: go, go but change it, or go inside, with the best hour of the day.

## Steps

1. Symptoms now (chest pain, trouble breathing, confusion in the heat): crisis rule, nothing else.
2. Place: use the town and state from this chat. Not given: ask once for the town, and answer in general terms meanwhile. Never a street address, never a place taken from the private profile without asking.
3. `python3 -I scripts/daycheck.py outside --place "Town, ST"`. It gives the air index now and its lowest and highest hour, UV, the forecast and official alerts. It is a model estimate: for a close call, or in smoke, send them to airnow.gov.
4. What the person said wins for the color ("it is orange") until the live number says otherwise; then show both with the time.
5. Take the meaning of the color, the heat level or the wind chill from the official page (AirNow, National Weather Service), read today or in the bot's environment sheet.

## Turning it into a decision

| Situation | Default |
|---|---|
| Green, yellow | Go. Unusually sensitive people watch for symptoms on yellow |
| Orange | Healthy adult: shorter and easier, away from traffic, or shift to the best hour. Sensitive group: move inside or keep it light |
| Red | Long or hard effort goes inside. Sensitive groups avoid it |
| Purple, maroon | Inside for everyone, windows closed |
| Heat advisory or warning, heavy humidity | Early or late, shade, water, shorter; inside when a warning is active |
| Thunder heard | Inside, and 30 minutes after the last thunder |
| Ice, extreme cold warning | Inside |

Ozone peaks in the afternoon: go early. Smoke has no safe hour by the clock: use the live number. Indoor air is only better with windows closed and a filter.

Who counts as sensitive comes from the official page: heart or lung disease, children, older adults, pregnancy and others. Ask "does any of these fit you?" Do not work it out from a medicine or a relative. Some blood pressure, allergy and mood medicines make heat harder to bear: name the question for the pharmacist, change nothing.

## Answer

A plain "go or not" question still needs a source for each health claim, so use the bot's normal evidence form and keep it short: 3 to 4 evidence rows. First sentence: the decision and the hour. Say when to stop: coughing, tight chest, dizziness, chills or confusion.

## Travel notices

`daycheck.py travel --country "Name"`. Give the level, date and link. The feed can miss a country that is listed only on the notice page.

Test after any change: `python3 -I scripts/test_daycheck.py --live`.
