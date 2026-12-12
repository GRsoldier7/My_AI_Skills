---
name: idea-triage-fit-score
description: >-
  Use when the owner pastes or forwards a batch of ideas (e.g. a daily
  AI-generated ideas or productivity digest) and wants a second deep look at
  what, if anything, to implement in the lab, automations, workflows, or
  businesses, and what to learn.
metadata:
  version: "1.0.0"
  domain-category: grok-bot-team
  last-reviewed: "2026-12-10"
---
# Idea Triage and Fit Score

Advise only. Most ideas should land in Park; that is the skill working.

## 1. Intake
1. Split the batch into discrete ideas, one line each. Strip filler, hype, and marketing language.
2. Record source and date for every idea.
3. Dedupe against the radar note. Same idea seen before: update its entry, bump the recurrence count, and do not re-analyze unless something changed (new release, new evidence, new owner need).

## 2. Ground truth
Read the owner's stack inventory note first. Never assume a component, service, or subscription exists. Anything not confirmed there is marked `unverified`, and Fit is capped at 3 until verified.

## 3. Score (1-5 each, 5 = best)
| Axis | Question |
|---|---|
| Fit | Works with the current stack, with few new parts? |
| Payoff | Value gained. Name the kind: time saved, revenue, risk reduced, or knowledge gained. |
| Effort | Inverse: 5 = under an hour, 1 = weeks. |
| Risk | Reversibility: 5 = trivial undo, 1 = hard to undo or touches data/credentials. |
| Evidence | Novelty vs hype: 5 = reproducible source cited, 1 = pure claim. Cite the source or mark `unverified`. |

**Composite** = Fit + Payoff + Effort + Risk + Evidence (max 25).

**Rings** (adapted from the Thoughtworks Technology Radar; rings renamed, Hold = Park):
- **Adopt**: composite 21+, and Fit >= 4, Risk >= 4, Evidence >= 4.
- **Trial**: composite 17-20, and Fit >= 3, Risk >= 3. Small experiment worth running.
- **Assess**: composite 12-16. Worth watching or reading; no build yet.
- **Park**: everything else. **Default.** Also forced for any idea with Evidence <= 2 or an unverified core component.

Max 3 deep dives per batch. If more qualify, rank by composite and Park the rest with a note.

## 4. Deep dive (Adopt/Trial only)
One page, in the format of the `homelab-decision-record` skill. Point to it for rollback and decision structure; do not duplicate it here. Include:
- What it is, in two sentences.
- Fit: components touched (from the inventory note).
- First experiment: small, reversible, time-boxed.
- Success metric: a number or an observable outcome, plus the date to judge it.
- Cost: money and tokens, estimated.
- Rollback: exact undo, per the decision-record format.
- Who builds it: the owner, the builder agent, or a mix.

## 5. Value angles
For each deep-dive item, one line each:
- **Business leverage**: consulting offer, client deliverable, or content piece it could become.
- **Skill growth**: what the owner learns by building it.

## 6. Weekly learning pick
One concept per week, tied to an Adopt/Trial item or a known gap in the inventory note.
- 1-2 primary resources (official docs, original paper, maintainer talk), cited with title and link. No listicles.
- A 30-60 minute hands-on exercise in the owner's own lab, safe and reversible.
- If nothing is tied to the week's batch, pick from the oldest known gap.

## 7. Output
1. **Radar note update**: apply changes to the table (template below).
2. **Chat digest**: only items clearing the value bar (Adopt/Trial, plus the learning pick). If none cleared it, say so plainly in one line.
3. **Handoff**: approved plans go to the builder only after the owner's explicit yes, per item. Silence is not approval.

## Radar note template
```
# Idea Radar
Last updated: <YYYY-MM-DD>

| Idea | Ring | F | P | E | R | Ev | Total | First seen | Seen x | Next action |
|---|---|---|---|---|---|---|---|---|---|---|
| <short name> | Trial | 4 | 4 | 4 | 4 | 3 | 19 | <date> | 2 | Run experiment by <date> |
```
Below the table: `Source:` and `Unverified:` notes per idea; `Ring changes:` this batch.

## Digest template
```
Idea triage <YYYY-MM-DD>: <n> ideas reviewed, <n> new, <n> recurring.
Cleared the bar:
- <idea> -> <Adopt|Trial>. Why: <one line, with payoff type>. First step: <one line>.
Learning pick: <concept>. Read: <source>. Try: <exercise, minutes>.
Parked/Assess: <count>, see radar note.
Self-score: <0-10>
```
If nothing cleared the bar: "Nothing cleared the bar this batch. Radar note updated."

## Guardrails
- Advise only. This skill never changes a system, config, or credential.
- Heavy analysis (bulk scoring, source lookups) runs through the owner's API scripts, not chat tokens. Chat gets the digest only.
- No secrets, hostnames, or personal names in the radar note or digest; use placeholders.
- Never inflate hype. No source means `unverified`, and `unverified` caps Evidence at 2.
- Self-score the output 0-10 (accuracy, groundedness, brevity). Below 8: revise, or state that nothing cleared the bar.

## Automated pipeline (when the owner's idea-pipeline script is available)
Run the heavy steps as one script call instead of in chat. It saves the brief, fetches every cited link, has a free model check each numeric claim against the fetched source text (matches, not in source, contradicts), scores the ideas with this rubric in one quality-tier call, appends to an append-only ledger and the radar file, and writes a short digest. Relay only the digest.
- Treat "not in source" as unverified, not as false; abstract-only sources often omit details that are in the full paper.
- Log the owner's call on each idea (adopt, trial, assess, park, reject) and each field-test result (win, neutral, loss, with evidence) in the ledger, so the weekly feedback note reflects real decisions.
- Weekly feedback note: built only from ledger facts, with no model writing it. The owner pastes it into the source idea task's instructions so the next briefs build on what was adopted and stop repeating parked themes.
- Ask the source task to end each brief with a machine-readable block (ideas, sources, claims with exact source quotes, target, effort, success metric); the script prefers that block when present.

## Common mistakes
- Scoring Fit without reading the inventory note.
- Re-analyzing a recurring idea with no new information.
- Treating a vendor demo or social post as evidence.
- Deep-diving four or more ideas to look thorough.
- Promoting an idea to Trial because it is exciting rather than because it scores.
- Writing a plan with no rollback or no success metric.
- Handing off to the builder before an explicit yes.

_Adapted from: Thoughtworks Technology Radar (ring concept: Adopt/Trial/Assess/Hold). Plan format reuses the homelab-decision-record skill._
