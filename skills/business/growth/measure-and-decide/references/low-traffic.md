# What to do instead of a test

Most small sites cannot run a useful A/B test. That does not stop you from improving the page. Work down this list.

## 1. Fix clear faults

A broken form, a button hidden on a phone, a wrong price, a page that does not load. Nobody needs a test to fix these. Fix them, check them, done.

## 2. Watch five to eight people

This shows where people get stuck and why. It does not show how many. Never turn it into a percentage.

- Invite people who could be customers. No staff, friends or family.
- Ask for consent before you record anything. Keep recordings private and delete them on a set date.
- Give a goal, not a path: "You need a quote for a small repair. Show me what you would do." Do not name the button.
- Stay silent. If they ask, answer "What would you do if I were not here?"
- Write down what they did, where they stopped, and what they said.
- Fix what stopped several people. Then watch new people on the new page.

A bot can write the tasks and sort the notes. Contacting people, paying them and recording them needs the owner's yes.

## 3. Ship one bold change you can undo

Small traffic only shows big effects. Change the offer message, the page order or the form length, not the button color. One change at a time, or you will not know which one mattered.

Write this before it goes live:

```
Change: <one sentence>
Why: <what we saw that points to it>
Before: <conversions>/<visitors>, <start> to <end>, full weeks
After window: same length and same weekdays, <start> to <end>
Undo trigger, at once: <a fault, for example: the form fails, or no lead by a date when some were certain>
Undo trigger, at the end: <N> or fewer conversions per <visitors> visitors
Who undoes it, and how: <role>, <the exact step back>
Also changing in this window: <ads, prices, season, or "nothing known">
```

Where N comes from: `ab_math.py verdict` prints it. It assumes the same traffic and the same length before and after. If the traffic turned out different, run `verdict` again with the "before" rate and the new visitors a week, and use that count.

Do not use a rule such as "undo if it falls 10% in a week". At 1,400 visitors a week and a 6% rate, that rule fires in about one week out of four when nothing changed. The test `test_ten_percent_rule_is_noise` simulates it.

A drop smaller than the trigger can stay hidden. Say so in the plan.

## 4. Report before and after as an observation

```bash
python3 scripts/ab_math.py result --a 330/5600 --b 290/6100 --before-after
```

- Use whole weeks and the same weekdays. Use the same season if you can.
- Use closed windows only. If a lead takes days to arrive, wait that long first.
- Keep three lines apart:

```
Seen: the lead rate was 5.9% in the four weeks before and 4.8% in the four weeks after.
Possible reasons: the shorter form, the end of the ad campaign, the holiday week.
What would settle it: undo the form for four weeks and see if the rate returns.
```

Write "after the change the rate was lower". Never write "the change lowered the rate". Only a fair test can say that.
