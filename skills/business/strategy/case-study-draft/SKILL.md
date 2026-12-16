---
name: case-study-draft
description: >-
  Use when drafting a one-page case study or proof asset from a real,
  approved client engagement for e7-client-growth. Drafts only; never
  sends, publishes, or contacts a prospect. Stops if there is no approved
  engagement or if Aaron has said there are no past clients.
metadata:
  version: "1.1.0"
  domain-category: strategy
  last-reviewed: "2026-12-16"
  origin: coreyhaines31/marketingskills
  origin-path: "skills/sales-enablement/SKILL.md; skills/copywriting/SKILL.md"
  origin-sha: "913b9028f33948979784d5fe012f604d42eb9b7c"
  license: MIT
---

# Case study draft

## Guardrails

- Drafts only. Never send, post, publish, email, or contact a prospect or client.
- Never invent clients, logos, revenue figures, percentages, timelines, or quotes.
- If there is no real, approved engagement, or Aaron has said there are no past clients of the firm, do not draft a real case study. Say that no approved case is available and stop. A labeled `[HYPOTHETICAL TEMPLATE - NOT A REAL CASE]` with placeholder sections only is optional; it must not present invented facts as real.
- A pending or unwon deal is not a case study. A deal brief or discovery plan is not a case study. Do not name a private prospect; refer to "the named prospect in the bot's CONTEXT" if needed.
- Client approval is required before any real case is used, even when anonymized. Record approval status (pending, granted, or denied). Do not proceed if denied.
- Every metric needs a source; otherwise tag `[VERIFY]` or omit it.
- Check CONTEXT and history before drafting so work Aaron already completed is not redone.
- No secrets, credentials, RFC1918 or tailnet IPs, lab hostnames, lab paths, connection IDs, surnames, or private client names.
- Heavy prose runs on your own OpenCode or Claude provider (see `api-first-heavy-work`). Never a GPT/codex model, never the retired `scripts/llm.sh`.

## Workflow

1. Read the bot's CONTEXT and history for existing deal records, delivery records, and any statement that there are no past clients.
2. If no approved engagement exists, output: "No approved case study engagement available. Cannot draft a case study without a real, client-approved engagement." Optionally attach the labeled hypothetical template. Stop.
3. If an approved engagement exists, record "Client approval: pending / granted / denied." Pull scope, timeline, and delivered outcomes only from CONTEXT, history, or files Aaron pointed to. Do not infer unrecorded results.
4. Draft at most one page, about 300 words:
   - Headline: a specific outcome, not a generic "Case Study" title
   - Situation: 2-3 sentences on the problem before the engagement, using the client's language where it is on record
   - Approach: 2-4 bullets, each one on record. Fewer true bullets beat a filled-in step ("we reviewed how it was done")
   - Results: 3-4 quantified outcomes, each with a source, or omitted. No number on record? Name the concrete change in the work ("the Friday report now builds itself"), never a percentage you worked out yourself
   - Client voice, only if approved: one short quote with attribution scope, never invented
5. Read the draft once more, only for claims that crept back in. Five usual ways:
   - a condition dropped: the source says "in the pilot team", the draft says "the company"
   - a hint turned into a fact: "they renewed" becomes "they were delighted"
   - a softer form of something you were told not to claim
   - a title, certificate or partner status nobody gave you
   - for an anonymous client, a detail that points to them: a town, a site name, an exact headcount. Write "one depot", not the town
   Fix each, or list it under the draft as a question for Aaron.
6. Footer: "Draft, not sent, not published. Client approval: [status]. All metrics [VERIFY] unless sourced."
7. Return the draft to Aaron only.

## Credit

Adapted from Corey Haines, [marketingskills](https://github.com/coreyhaines31/marketingskills) (`skills/sales-enablement/SKILL.md` and `skills/copywriting/SKILL.md` (no dedicated upstream case-study skill; proof-asset and one-pager ideas only)), commit `913b9028f33948979784d5fe012f604d42eb9b7c`, MIT License. Copyright (c) 2025 Corey Haines. This text is a rewrite for Aaron's Grok Bot team, not a copy of the upstream skill. The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. The Software is provided "AS IS", without warranty of any kind.
