---
name: concise-architecture-plans
description: "Writes a short architecture or plan for a user's request in a fixed order: recommendation, scope, lifecycle states, guardrails, first steps, and decisions with defaults. Use when the user asks for a plan or architecture, especially when they want it concise."
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-12-26"
---

# Concise architecture plans

## Procedure
1. Read the request and the context it depends on. Note what is already decided and what is still open.
2. Lead with one clear recommendation in one or two sentences. Do not open with background.
3. State the scope: what is in, what is out, and what is explicitly not being built or changed now. Scope out anything that would act on live systems, spend money, or delete data unless the user asked for it.
4. Give the lifecycle as five named states or steps, in order. Each gets one line. Name the trigger that moves an item from one state to the next.
5. Give guardrails as short hard limits: what is never touched, and what stops the process (size, age, capacity, or backup thresholds). Each limit needs one clause of why it exists.
6. Give the first three steps in order. Mark the step that needs the user's approval.
7. List the decisions the user must make. For each, give a recommended default and at least one alternative. Keep the list to what truly blocks progress.
8. State what is not yet verified, in one short list. Do not claim checks that were not run.
9. Keep the whole answer under about 500 words. Cut any background the user did not ask for.

## Pitfalls
- Do not present an unverified option as recommended. Pitfall: the user then approves something based on a guess; mark it as an estimate or an open question instead.
- Do not propose deleting data without a dry run, a quarantine period, and a named approver. Reason: deletion cannot be undone.
- Do not restate earlier history or previous drafts unless they change the decision. Reason: the user wants focus, not background.
- Do not write rules that a bot cannot follow with its own access. Reason: a plan the owner cannot execute is not a plan.
- Do not claim that a step has run when only a plan or a staged file exists. Reason: it misleads the user about what is live.
- Do not reuse a previous recommendation after the facts change. Reason: a stale recommendation can cause harm.

## Output format
- Heading with the decision, then the sections in the order above.
- Use short tables only where they make comparison faster, such as prices or options.
- One file path for any full write-up, if one exists. Do not dump long text.

## Checks before sending
- The answer opens with the recommendation.
- It has the five states, guardrails, first three steps, and decisions with defaults.
- It is under 500 words.
- Every number has a source or is labeled an estimate.
- Every decision has a default, and each default is marked as recommended or not.
