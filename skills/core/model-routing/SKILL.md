---
name: model-routing
description: >-
  Use before starting any task that spends model tokens, and whenever a task
  stalls or a result fails review: pick the least-expensive model that reliably
  completes this kind of task, and escalate only on a named trigger. Routine
  work goes to the cheap tier without asking. Deep-class work (an architecture
  or plan, a decision with money, legal, health or security weight, conflicting
  evidence, a deliverable that goes out under the owner's name, two failed
  attempts) goes to the deep-thinking tier automatically, also without asking.
  Covers the four-tier order, go-deep and stay-cheap triggers, the per-provider
  mechanism for a deep step, drop-back rules, and the record to leave behind.
  Also use when reviewing bot or routine costs, when credits run low, bot sprawl
  is suspected, or new automation needs cost controls: produces a ranked cost
  plan. Complements the automatic fallback already configured on every agent; it
  does not replace it.
metadata:
  author: aaron-deyoung
  version: "2.0"
  domain-category: core
  adjacent-skills: api-first-heavy-work, skill-and-prompt-evals, failure-recovery
  last-reviewed: "2026-12-14"
---

# Model Routing

**Rule:** quality outranks savings. A lower tier is right only when its output passes the same check the top tier would have to pass. When it does, the cheapest model that passes wins.

**Both directions are automatic.** Nobody waits to be asked. Routine work drops to the cheap tier up front. Deep-class work goes to deep thinking up front. Name the trigger in the task note; do not open a question for it.

## Tiers (default order, lowest first)

| Tier | Model | Use for |
| --- | --- | --- |
| 1 | `opencode-go/glm-5.3-flash` | Routing, triage, short answers, summaries, formatting, mechanical edits, classification, extraction from text you already have |
| 2 | `opencode-go/glm-5.4` or `opencode-go/deepseek-v4-pro` | Multi-step execution, code changes, drafting, analysis with several sources, structured outputs (JSON, tables, plans) |
| 3 | `claude-sonnet-5-5` | Final-quality prose going to a person, review of work written at Tier 2 |
| 4 (deep thinking) | `claude-fable-5-2` or `claude-opus-5-5`, reasoning effort `high` | The deep-class triggers below, and anything a Tier 3 answer failed to resolve |

These are the team's current defaults. Confirm a model is still offered (`openbot.list_models`) before relying on it; if one is gone, use the next model in the same tier and flag the gap to the Skill Specialist. Effort `xhigh` and `max` exist on the Tier 4 models and are not used unless the owner asks for them.

## Stay cheap automatically (Tier 1 or 2, no asking)

- Short answers, status lines, summaries, reformatting, renaming, classification, extraction from text already in hand: Tier 1.
- Normal multi-step work in the bot's own lane: Tier 2.
- Long or repetitive work: send one representative item first at the chosen tier. If it passes its completion check, continue at that tier for the rest.

## Go deep automatically (Tier 4, no asking)

Any one of these sends the hard step to Tier 4 before the first attempt, not after a failure:

- **Architecture or plan:** a system design, a migration, a rollout plan, anything later work will be built on.
- **A decision with weight:** money, legal, health or security consequences, whatever the size of the number.
- **Conflicting evidence:** two sources, two measurements or two bots disagree and the answer depends on which is right.
- **Out under the owner's name:** a proposal, contract wording, client email, report or public page that the owner sends or publishes as their own.
- **Two failed attempts at a lower tier:** the output missed its completion check twice with no new information. Change tier, not wording.

**When unsure, go deep.** The cost of a deep step is small next to the cost of a wrong decision.

## Move one tier up (Tier 3)

- **Long-form prose for a person** that is not going out under the owner's name.
- **High-stakes review** of work that carries no money, legal, health or security weight.
- **Cross-model review required:** the team rule asks for a judge from a different model family than the one that drafted. Put the judge one tier above the drafter, or at Tier 4 when a trigger above also applies.

## Do not escalate

- For retries of a failure caused by a tool, a missing input or a permissions block. A stronger model cannot fix those; use `failure-recovery`.
- For bulk work that passed its sample at the lower tier.
- Because the task "feels important" and no trigger above names it. In that case judge the completion check, not the feeling.

## Procedure

1. **Classify the task.** Label it: mechanical, standard, move-up, or deep-class (name the trigger).
2. **Start at the tier the label gives.** Mechanical work starts at Tier 1. Standard work starts at Tier 2. Deep-class work starts its hard step at Tier 4.
3. **Run the hard step as its own call.** Send the deep step to Tier 4 on its own, with everything it needs in the brief (see the mechanism below).
4. **Check the result against the completion check.** A deep answer that fails the check is not a pass.
5. **Drop back after the hard part.** The moment the deep step returns, return to the working tier for the rest: formatting, assembly, file writes, routine follow-up, the final report.
6. **Record the choice.** In the task's history line, note the tier used, any deep step with its trigger and the model that ran it.

## No model swap in the middle of a chat

The price break for reused context is paid per model. Switching the chat's own model part-way through throws that away on both sides. So:

- The chat stays on the model it started with.
- A deep step is a separate call: a sub-task, or a hand-off to another bot. It does not change the chat's model.
- The reasoning effort of the chat is a setting the owner changes. This skill never changes it.

## How a deep step runs, per provider

Tested on Dec 14, 2026. Use the row that matches the bot's provider.

**Claude-provider bots:** use the `Agent` tool with its `model` option. Set it to `fable` for `claude-fable-5-2` or `opus` for `claude-opus-5-5`; the values `sonnet` and `haiku` run a cheaper step. Use `subagent_type` `general-purpose` and `run_in_background` false, so the answer is back before the chat goes on. Pass the brief, the completion check, and the instruction to use no tools the brief does not ask for. The sub-agent's answer comes back into the chat as a hand-back report, and the chat continues on its own model.

**OpenCode-provider bots:** two routes, and the first one has a limit.

- **Own provider, stronger effort:** the sub-task tool takes `provider/model#effort`, for example `opencode-go/deepseek-v4-pro#max`. This raises the effort inside the bot's own provider. The OpenCode Go list has no Sonnet, Fable or Opus model, so this route cannot reach Tier 3 or Tier 4.
- **Hand-off to a Claude-provider bot:** for a true Tier 3 or Tier 4 step, send the step with `openbot.send_message` to a bot that already runs `claude-fable-5-2` or `claude-opus-5-5` (find one with `openbot.list_agents` and `openbot.read_agent`), with `expectsReply` true. Ask for the deep step's result only; the sending bot does the remaining work at its own tier.
- Never pick a GPT model, even when the provider list shows one. OpenCode and Claude models only.

**Either provider:** when the deep model is not offered, use the next model in the same tier and say so in the note.

### Brief for a deep step

A deep step gets one message that stands alone, because the model or bot that runs it cannot see this chat:

- the goal and the full question, in plain words;
- the facts and source excerpts it needs, and nothing private the step does not need;
- the completion check: what a correct answer must contain;
- the output shape and a length limit;
- for a hand-off: which risky actions are approved for this step (normally none) and what finished looks like.

## Heavy work

Substantive drafting, research, analysis and code drafts follow `api-first-heavy-work`: they run on the owner's own accounts, cheapest tier that passes first. The retired team script (`scripts/llm.sh`) is no longer used. Heavy work runs through the bot's own provider, as a sub-task at the tier this skill picks, or as a hand-off to a bot on that tier. OpenCode and Claude models only; never GPT (codex). An outside API key is used only when the owner asks for it.

## Routine and fleet cost review

Per-task routing covers one call. When the question is the whole monthly bill, run the usage audit in `references/usage-audit.md`: inventory every bot and routine, find the few that drive most of the spend, classify each fix, rank by return, and add cost controls to new automation. Deliver a plan; change nothing without approval.

## Output

```
Routing: <task label> | Working tier <n> (<model>) | Deep step: <trigger> -> Tier 4 (<model>), via <sub-task | hand-off to <bot>> | or none
Cost review: Current spend <amount or VERIFY> | Top drivers <list> | Start here <one recommendation>
```

## Limits

- This skill grants no new model access or permissions. It changes nothing about spending caps; stop and report before crossing a cap.
- Never pick a model because it is newer or better known. Pick it because a tier table row or a trigger named it.
- A lower tier is judged on the completion check, not on how polished the text looks.
- A deep step reads and reasons. It does not send, publish, pay, delete or change a setting unless the user approved that action separately.

## Credits

_Drafted new for the team (Dec 13, 2026) from the E7 Agent Capability Hub assessment. The usage-audit reference was folded in from the team's bot-usage-cost-optimizer skill (v1.1, Dec 2026; original kept in the repo archive). No upstream wording copied. Version 2.0 (Dec 14, 2026) adds the deep-thinking tier, automatic routing in both directions, and the per-provider mechanism._
