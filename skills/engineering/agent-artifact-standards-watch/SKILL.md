---
name: agent-artifact-standards-watch
description: >-
  Use when maintaining compliance with published specs for agent-native Markdown, HTML, and artifact standards. Produces a dated tracker table and monthly refresh recipe: re-fetch all source URLs, record dates and status changes, update dependent skills, and flag [VERIFY] items. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-11-29"
  adjacent-skills: markdown-native-agent-files, html-artifact-craft, artifact-qa-checklist, seo-agentic
  review-trigger: "A source publishes a new version, a tracker URL returns 404 or new content, a status label changes, or a calendar month has passed since last-reviewed."
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

## Guardrails

- Before writing or updating any current-state row, read references/standards-tracker.md and copy status, authority, and URLs from that table. Do not invent them.
- The table in references/standards-tracker.md must list each tracked item with columns: name, status (spec / convention / proposal), authority, source URL, fetched_at_ct (America/Chicago, label CT), notes.
- Fetch date format: YYYY-MM-DD CT (e.g., "2026-11-29 CT"). Refetch the page body (not headers only). Record HTTP status, and Last-Modified or ETag when present.
- Do not invent adoption numbers, client support matrices, or threshold values. If a source is silent, do not guess; add [VERIFY] item.
- Use only these status labels: spec (W3C, IETF, or an official published specification or official extension), convention (community agreement, not a formal standard), proposal (draft or pre-release). Tools that are not standards get a note, not a forced label.
- Never mutate tracker source text or URLs. If a URL moves or changes status, document it in notes and flag adjacent skills for review.
- Run tracker refresh on calendar month boundary or when any source URL is known to have published a new version.

## Workflow

1. **Initial tracker construction**: For each tracker row, create one row: name (spec identifier or file name), status (spec/convention/proposal), authority (W3C, Linux Foundation, GitHub org, etc.), source URL (direct link to spec, repo, or landing page), fetched_at_ct (2026-11-29 CT), notes (version, brief change summary, or [VERIFY] flags).
2. **Monthly refresh recipe**: 
   a. On the first run of each calendar month, or sooner if a source is known to have changed, refetch each tracker URL.
   b. GET the body, not only headers. Record HTTP status. Use Last-Modified or ETag when present; otherwise hash the body or record a dated version string from the page.
   c. If Last-Modified or content differs from previous row, record new fetched_at_ct (CT timezone).
   d. If status changes (e.g., proposal -> spec), update status column and document in notes.
   e. If URL is 404 or permanently redirects, mark notes with "[URL DEAD]" and add [VERIFY] item.
   f. If no changes, record same fetched_at_ct and add "No change" in notes.
   g. Update the tracker file (do not push or merge). Flag markdown-native-agent-files, html-artifact-craft, artifact-qa-checklist, and seo-agentic when a status or threshold they cite has changed.
3. **[VERIFY] item handling**: Document uncertain facts (e.g., "Client support for X unknown", "Adoption rate not public") in adjacent skill as [VERIFY] with a note to remove when source is confirmed.
4. **Dependent-skill update**: If a tracker URL status or threshold changes, manually re-review and update the adjacent skill SKILL.md that cites it. Flag the skill for re-validation.
5. **Tracker table compactness**: Keep under 80 lines total; use abbreviations (e.g., "W3C Rec" for W3C Recommendation) in notes to save space.

## Anti-patterns

- **Guessing adoption or client support**: "Everyone uses it" or "80% of agents support X". If not in source, omit or flag [VERIFY].
- **Stale fetched_at_ct**: Row shows "2026-11-29" but it is now 2026-12-29; refresh date is never current. Update every month or flag [VERIFY] with staleness warning.
- **Incorrect status label**: Calling a draft spec a convention or a convention a spec. Use only the three labels: spec, convention, proposal.
- **Mutating source text in this skill**: Do not invent source URLs. Quote the fetched page or add a [VERIFY] item.
- **Skipping adjacent-skill notification**: Status change to llms.txt or WCAG 2.2 affects markdown-native-agent-files and html-artifact-craft; must notify and re-validate.
- **Tracker bloat**: Adding extra columns or long narrative notes. Keep the table scannable; put unverified items in a [VERIFY] list.

## Failure modes

- **URL returns 404**: Source moved or deprecated. Add [URL DEAD] in notes, add [VERIFY] item in adjacent skill, and do not update skill SKILL.md claim until new URL is confirmed.
- **Last-Modified header missing**: Some URLs do not support HTTP caching headers. Use ETag, page content hash, or manual version check (e.g., date in page title or footer). Document method in notes.
- **Timezone confusion in fetched_at_ct**: Recording UTC instead of CT; refresh recipe says CT. All dates in this tracker must be "2026-11-29 CT" format, not ISO 8601 Z.
- **Missed monthly boundary**: If last-reviewed is from a prior calendar month, run this skill before relying on a current-state claim. Do not create a new routine unless Aaron says yes.
- **Updating sibling skills without a source change**: Do not edit sibling SKILL.md files unless a tracker row they cite has changed.

## Composability

- **markdown-native-agent-files**: Cites SKILL.md spec, AGENTS.md Linux Foundation AAIF, llms.txt v2.1, auth.md WorkOS, portable-ai-instructions. Watch for spec version bumps and founding-member changes.
- **html-artifact-craft**: Cites WCAG 2.2, Core Web Vitals (updated 2024-10-31), MCP Apps spec 2026-01-26. Watch for W3C Recommendation updates, Google Core Web Vitals thresholds, MCP stable release.
- **artifact-qa-checklist**: Cites WCAG 2.2 and Core Web Vitals indirectly via html-artifact-craft. No direct tracker-row dependency; flag if html-artifact-craft standards change.
- **seo-agentic**: Owns llms.txt indexing and agent discovery SEO; watch llms.txt v2.1 or later and linuxfoundation.org announcements.

_Drafted new. Status-label idea from agentnative.build/reference (Updated 2026-10-24). All current-state rows cite URLs fetched 2026-11-29. No wording copied._
