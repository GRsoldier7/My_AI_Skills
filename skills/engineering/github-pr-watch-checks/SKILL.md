---
name: github-pr-watch-checks
description: "Checks open GitHub pull requests for merge conflicts and failing checks within a fixed token budget, then reports only new hits. Use for scheduled or on-demand PR watch runs, or when a PR check reads the wrong conflict field or exceeds its token target."
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-12-26"
---

## Procedure

1. **List open PRs first.** Use a list or search call to get the PR numbers, titles and `mergeable_state`. Do not open full PR bodies yet. Why: the list is cheap, and most PRs need no full read.

2. **Detect conflicts from `mergeable_state`.** Read `mergeable_state` from the pull_request_read result and treat `"dirty"` as a conflict. `"clean"` and `"unstable"` are not conflicts. Never look for a `mergeable` field: the GitHub MCP get response does not return it, so that check always reads null and never finds a conflict.

3. **Read failing checks only where needed.** Open a full PR read only for PRs the check actually needs, such as those flagged dirty or with a failing status. Why: full PR bodies are the largest token cost in this job, and a single large automated-dependency PR can use over half the budget alone.

4. **Triage long text with a cheap model or filter.** Pass PR bodies, diffs and logs to a low-cost model or a script that extracts the needed lines. Keep the main model for the decision and the report. Why: triage needs no deep reasoning, and the main model costs much more per token.

5. **Do not shrink coverage on your own.** Skipping an author class (such as automated dependency bots), lowering the PR cap, or checking conflicts less often all reduce what the check covers. Propose such changes as named options with the token saving and the coverage lost, and apply them only after the owner's explicit yes. Why: a silent cut hides real conflicts from the owner.

6. **Report only new hits.** Compare the result with the previous run's log. Report PRs that are newly dirty or newly failing, and list known backlog separately as a count. Why: repeated known items bury the new signal.

7. **Measure and log the run.** Record the tokens used, the number of PRs fully read, and the hit counts. Write one line to the run history using the logging script. If tokens exceed the flag line, say so in the report and propose the smallest fix.

## Targets
- Token target: about 8,000 per run. Flag line: 12,000.
- Coverage: all open PRs get the conflict check through step 2, even if full reads are limited.

## Checks before reporting
- The conflict field used is `mergeable_state`, not `mergeable`.
- The number of PRs fully read matches the plan, not every open PR.
- The token figure is measured for this run, or marked as an estimate.
- Any coverage change is listed as a pending option, not applied.
- The result line is written to the run log.
