# Usage audit: routine and fleet cost

Cut bot and routine usage substantially without losing value. Draft a plan; change nothing without approval.

## Workflow
1. **Inventory** each bot and routine: purpose, schedule, cost per run, runs per month, monthly cost, last useful output, value (critical/useful/optional/unknown). Never invent usage numbers; pull them from the usage dashboard or ask.
2. **Find the 20% driving 80% of spend** and start there. Red flags: hourly where weekly would do, no useful output in 30+ days, overlapping bots.
3. **Classify** each item: keep, reduce frequency, merge, make event-driven, use a cheaper model, or retire (approval required).
4. **Scan for waste:** re-reading big context every run, polling without change detection, duplicate bots, verbose outputs, browser use where an API or connector exists, loops without max iterations, oversized context.
5. **Rank fixes by ROI:**
   - Model routing: small or free models (or outside API keys) for classification, extraction, formatting, and first drafts; large models only for hard reasoning.
   - Schedule: hourly to daily or event-triggered; daily to weekly or on-demand.
   - Change detection: check a hash, timestamp, or count first and exit if unchanged.
   - Context and output caps: summarize history, cap max_tokens, use structured output.
   - Dedupe and batch: merge overlapping routines and share fetched data.
6. **Cost controls for new automation:** per-routine budget caps (alert at 80%, stop at 100%), iteration and time limits, graceful degradation (smaller model, then cache, then queue, then pause and notify).

## Find which bot is using up the low-cost plan

Run this before you blame a bot or propose a model change.

1. **Read the plan's meter** and note the time of the reading and when the period started.
2. **Add up the use for the same period** from the sources that hold it: OpenCode's own session log and the helper's `calls.jsonl`. The script reads both and changes nothing:
   `python3 scripts/go_usage.py --db <OpenCode session database> --calls <the helper's calls.jsonl> --since <start, ISO with zone> --until <end> --meter-from <start %> --meter-to <end %>`
   Do not rank bots from OpenBot's usage table alone, because it misses sub-agent and other use and can show a small part of a bot's real share.
3. **Check the total against the meter.** If most of the movement is explained, name the largest users with their points. If a large part is not, look for the missing source first and name no culprit.
4. **Before you propose another model, compare its fast and standard versions** on price and on monthly allowance, because points are cost divided by that model's own allowance, so both count:
   `points = list-price cost / the model's monthly allowance x 100`
   Work it out on the bot's real tokens. If the standard version does the same work for far fewer points and speed does not matter to the job, propose that before a different model.
5. **Get the owner's yes, switch, then read the meter again** after the bot's next normal run.

Limits of the script: it ignores time-of-day prices, the helper's calls carry no cached count, and free models are listed but not counted in points.

## Output
```
# Cost Optimization Plan
Current spend: [amount or VERIFY] | Top drivers: [list, % share]
1. [Change] - target, current cost, proposed action, est. savings, confidence, risk, [ ] approve
Start here: [one recommendation]
```

## Guardrails
- Never disable, reschedule, retire, or switch models without explicit approval.
- Mark unverified numbers [VERIFY]; rate risk and confidence for every change.
- Deliver a plan, not executed changes.

_Adapted from: alirezarezvani/claude-skills (llm-cost-optimizer), MIT._

## Where this meets model routing

"Use a cheaper model" is one fix among several. When the audit names it, the catalog route and the triggers in the main skill decide which model; the audit only says where to apply it. Do not route money, legal, or high-stakes review work down a tier to save cost; those triggers still hold.

_Origin: the team's bot-usage-cost-optimizer skill, adapted from alirezarezvani/claude-skills (llm-cost-optimizer), MIT. Folded into model-routing in Dec 2026._
