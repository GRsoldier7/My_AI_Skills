---
name: model-routing
description: >-
  Use before starting any task that spends model tokens, and whenever a task
  stalls or a result fails review: pick the least-expensive model that
  reliably completes this kind of task, and escalate one tier only on a named
  trigger. Covers the default tier order, escalate-when triggers, de-escalate
  rules, and the record to leave behind. Also use when reviewing bot or routine costs, when credits run low, bot sprawl is suspected, or new automation needs cost controls: produces a ranked cost plan. Complements the automatic fallback
  already configured on every agent; it does not replace it.
metadata:
  author: aaron-deyoung
  version: "1.1"
  domain-category: core
  adjacent-skills: api-first-heavy-work, skill-and-prompt-evals, failure-recovery
  last-reviewed: "2026-12-13"
---

# Model Routing

**Rule:** the cheapest model that reliably does the job wins. A stronger model is a cost you must justify with a named trigger, never a default.

## Tiers (default order, lowest first)

| Tier | Model | Use for |
| --- | --- | --- |
| 1 | `opencode-go/glm-5.3-flash` | Routing, triage, short answers, summaries, formatting, mechanical edits, classification, extraction from text you already have |
| 2 | `opencode-go/glm-5.4` or `opencode-go/deepseek-v4-pro` | Multi-step execution, code changes, drafting, analysis with several sources, structured outputs (JSON, tables, plans) |
| 3 | `anthropic/claude-sonnet-5.5` | Final-quality prose going to a person, high-stakes review, the cross-model quality pass |

These are the team's current defaults. Confirm a model is still offered (`openbot.list_models`) before relying on it; if one is gone, use the next model in the same tier and flag the gap to the Skill Specialist.

## Procedure

1. **Classify the task.** Label it: mechanical, standard, or escalate-class (see triggers).
2. **Start one tier below what you expect to need.** Mechanical work starts at Tier 1. Everything else starts at Tier 2.
3. **Run a small first slice when the task is long or repetitive.** Send one representative item at the chosen tier. If the output passes its completion check, continue at that tier for the rest.
4. **Escalate only on a trigger.** Move up exactly one tier, name the trigger in your note, and retry the same input.
5. **De-escalate after the hard part.** Once the hard step is done, return to the lower tier for the remaining work.
6. **Record the choice.** In the task's history line, note the tier used and any escalation with its trigger.

## Escalate when (named triggers)

- **Math, money, or legal text:** calculations that feed a decision, unit economics, contract or compliance wording, anything a person could act on to their cost.
- **Long-form prose for a person:** reports, proposals, client emails, web copy, more than about a page of finished writing.
- **High-stakes review:** a verdict that gates spend, a publish, a production change, or a kill/go decision.
- **Two failed attempts at the current tier:** the output missed its completion check twice with no new information. Change tier, not wording.
- **Cross-model review required:** the team rule asks for a judge from a different model family than the one that drafted.

## Do not escalate

- Because the task "feels important". Importance is not a trigger; the list above is.
- For retries of a failure caused by a tool, a missing input, or a permissions block. A stronger model cannot fix those; use `failure-recovery`.
- For bulk work that passed its sample at the lower tier.

## Heavy work goes through the owner's API keys

Substantive drafting, research, analysis, and code drafts follow the team's API-first rule (`api-first-heavy-work`): they run through the shared API script on the owner's keys, free models first, then the cheapest paid tier that passes review. This skill chooses the tier for that call. In-chat model choice and API model choice follow the same order: cheapest that passes.

## Routine and fleet cost review

Per-task routing covers one call. When the question is the whole monthly bill, run the usage audit in `references/usage-audit.md`: inventory every bot and routine, find the few that drive most of the spend, classify each fix, rank by return, and add cost controls to new automation. Deliver a plan; change nothing without approval.

## Output

```
Routing: <task label> | Tier <n> (<model>) | Escalations: <trigger -> tier, or none>
Cost review: Current spend <amount or VERIFY> | Top drivers <list> | Start here <one recommendation>
```

## Limits

- This skill grants no new model access or permissions. It changes nothing about spending caps; stop and report before crossing a cap.
- Never pick a model because it is newer or better known. Pick it because a trigger named it.
- Cheapest-that-passes is judged on the completion check, not on how polished the text looks.

## Credits

_Drafted new for the team (Dec 13, 2026) from the E7 Agent Capability Hub assessment. The usage-audit reference was folded in from the team's bot-usage-cost-optimizer skill (v1.1, Dec 2026; original kept in the repo archive). No upstream wording copied._
