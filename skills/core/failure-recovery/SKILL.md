---
name: failure-recovery
description: >-
  Use when any step fails, stalls, times out, returns an error or an empty
  result, or comes back without the effect you expected: one shared
  retry-escalate-fallback-rollback procedure so every bot recovers the same
  way instead of improvising. Covers diagnosing the failure type, what to try
  next, when to stop, how to undo a partial change, and what to report.
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: core
  adjacent-skills: evidence-before-claims, agent-run-forensics, model-routing, workbetter
  last-reviewed: "2026-12-13"
---

# Failure Recovery

**Rule:** never repeat the same failing call unchanged. Every retry must change something, and you must be able to say what.

## Procedure

1. **Stop and read the error.** Take the exact message or the observed state. Do not paraphrase it from memory.
2. **Name the failure type** (table below). The type decides the next move.
3. **Check what already happened.** Before retrying anything that writes, look at the destination: did the file, message, payment, or deployment land? A retry after an uncertain write can double the effect.
4. **Take the next move for that type.** One change at a time.
5. **Recheck the result against the completion check**, not just the absence of an error.
6. **Stop and report** when you hit a stop condition. Say what failed, what you tried, and the one thing that would unblock it.

## Failure types and next moves

| Type | Signs | Next move | Do not |
| --- | --- | --- | --- |
| Transient | Timeout, 5xx, rate limit, connection reset | Wait briefly, then retry the same call up to 3 times with growing waits | Retry more than 3 times |
| Bad input | 4xx validation, "invalid arguments", schema error | Fix the argument against the tool's declared schema and retry once | Guess argument names |
| Auth or sign-in | 401, 403, token expired, sign-in error | Use the saved key or sign-in flow for that service; if none, request it | Ask for a secret in chat |
| Missing input or permission | "not found", forbidden, capability missing, blocked by a limit or a safety check | Find the input or a supported path; if it needs the owner, stop and name the one action | Work around a limit or a safety check |
| Tool or service broken | Same error with correct input, service health check fails | Switch to an alternative route for the same outcome (another tool, the browser, the API, public data) | Keep hammering the broken route |
| Output quality | Call succeeded but the result fails its completion check | Change the model tier (see `model-routing`) or restructure the input; retry once per change | Reword the same request repeatedly |
| Partial change | Some steps landed, later steps failed, state is half-changed | Roll back what landed (below), or finish forward if that is safer; then report | Leave a half-applied change unreported |

## Retry budget

- At most **3 attempts** per step, each with a stated change.
- After the budget, or after **2 unchanged results with no new information**, stop retrying that step.
- Continue any independent work that does not depend on the failed step, then report both.

## Rollback

- Before a change that is hard to undo, note how to undo it (previous value, backup path, commit).
- If a multi-step change fails partway: undo the steps that landed, in reverse order, unless undoing is riskier than finishing (say so if you judge that).
- Record the rollback in the task's history line. A change without a rollback note is not done.
- Never delete data you did not create to "clean up". Ask first.

## Stop conditions (report, do not push on)

- Only the owner can fix it: a sign-in, a payment approval, a permission, a decision.
- A safety check, certificate block, or sandbox refusal. Report it; never work around it.
- A spend or usage cap is about to be crossed.
- Three attempts are used and the step still fails.

## Report

```
Recovery: <step> | Type: <failure type> | Tried: <change 1 -> result; change 2 -> result> | State: recovered | rolled back | stopped
Blocked by: <the one action that unblocks it, if stopped>
```

## Credits

_Drafted new for the team (Dec 13, 2026) from the E7 Agent Capability Hub assessment. Retry and rollback ideas align with AGENTS.md sections 7 and 9. No upstream wording copied._
