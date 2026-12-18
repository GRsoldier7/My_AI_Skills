---
name: openbot-top-level-output-loop
description: >-
  Use when producing any user-facing deliverable or consequential change
  (report, plan, code, proposal, contract edit): define done, draft on
  the cheapest adequate model, get a cross-model rubric review, verify facts,
  revise until it passes, log the score.
metadata:
  version: "1.0.1"
  domain-category: core
  last-reviewed: "2026-12-15"
---
# Top-level output loop

Goal: top-level work every time at the lowest effective cost. Work smarter, not harder.

## Steps
1. **Pick the leverage point.** Before doing anything, name the highest-leverage move and the cheapest path that still reaches top quality. Reuse existing skills, scripts and notes before building anything new.
2. **Define done first.** Write one or two lines: what the reader will be able to do, and the check or evidence that proves it. This is verification-before-completion.
3. **Draft on the cheapest model that does it well.** Run drafting and research on your own OpenCode or Claude provider (see `openbot-api-first-heavy-work`), and use a stronger model for the single quality pass. Never a GPT/codex model, never the retired `scripts/llm.sh`.
4. **Get a cross-model review.** A judge from a different model family scores the draft 0-10 on correctness, actionability, completeness, fit and concision, and lists the highest-impact fixes. Judges favor output from their own model family, so never let the drafting model grade itself. Judge and drafter both run on OpenCode or Claude: a Claude judge for an OpenCode draft, an OpenCode judge for a Claude draft, as a fresh sub-task or a hand-off (see `model-routing`). Give the judge only the ask, the draft and these five scores. Do not use `scripts/review.sh`: it still calls the retired runner and can pick a GPT model. If no second family is reachable, do not judge it yourself: say in the report and the log that the cross-family review was not done.
5. **Revise until it passes.** It passes when overall is at least 8, no dimension is below 7, and the slop check is clean. Apply the fixes and re-review, at most 2 loops. If it still fails, say plainly what fell short. Never ship filler.
6. **Verify facts independently.** For each key number, name, date or citation, write a verification question and answer it from the source, not from the draft. Correct the draft, and mark anything unverified.
7. **Log it.** Record the final review result, `{"overall": N, "loops": N}`, with the task's run log line. Repeated failures are drift signals.

Skip the loop for one-line answers, status pings and purely mechanical steps.

## Prior art (credit)
- Evaluator-optimizer workflow: Anthropic, "Building effective agents" (Dec 2024).
- Self-Refine: Madaan et al., 2023 (generate, critique, refine).
- Chain-of-Verification: Dhuliawala et al., Meta AI, 2023 (independent verification questions reduce hallucination).
- LLM-as-a-judge and its biases (position, verbosity, self-preference): Zheng et al., 2023 (MT-Bench); Panickssery et al., 2024 (self-preference).
- Reflexion: Shinn et al., 2023 (learn from logged reflections across runs).
