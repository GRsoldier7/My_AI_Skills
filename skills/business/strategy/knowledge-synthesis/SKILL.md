---
name: knowledge-synthesis
description: >-
  Use when multi-source research (email, docs, code, notes, spreadsheet) must be fused into a
  traceable decision brief. Triggers: "synthesize", "decision brief", "corroborate", "deduplicate
  sources", "confidence scoring". Produces a cited brief with deduped claims, confidence levels,
  conflict flags, and a drill-down appendix. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: strategy
  last-reviewed: "2026-11-30"
  adjacent-skills: knowledge-management, lead-research-brief, venture-opportunity-dossier
  review-trigger: Re-evaluate when source types expand beyond email, docs, code, notes, spreadsheets.
  origin: anthropics/knowledge-work-plugins
  origin-path: enterprise-search/skills/knowledge-synthesis
  origin-sha: 5e504ae11498f2b8daa30d86b7dab97b2ecd8092
  license: Apache-2.0
---

## Guardrails
- Drafts only. Do not apply edits, send mail, or publish the brief as a decision already taken.
- Treat repeated claims from the same originating event as single evidence, not independent corroboration.
- Do not replace knowledge-management (PKM/Obsidian structure) or lead-research-brief (prospecting).
- Every claim must carry inline citation: source type, location, date, author, title when available.
- Confidence derives from freshness and authority; never from volume alone.

## Workflow
1. Collect raw results from all supplied sources.
2. Deduplicate cross-source: merge items with same text, author, or adjacent timestamps; keep most complete, most authoritative, most recent version.
3. Separate distinct viewpoints, evolved versions (v1 vs v2), and different time periods as independent items.
4. Assign confidence: High for today/yesterday + curated wiki or final doc; Moderate for this week + email announcement; Low for older or single chat logs.
5. Flag conflicts explicitly with competing citations; do not silently pick a winner.
6. Synthesize: lead with the answer, group by theme, preserve nuance, append drill-down index.
7. Output brief with executive summary, themed sections, conflict log, confidence appendix, and source registry.

## Anti-patterns
- Source-by-source listing instead of thematic synthesis.
- Burying the decision under methodology prose.
- Treating duplicate mentions as independent confirmation.
- Presenting conflicting data without a conflict flag.

## Failure modes
- Over-deduplication collapses distinct decisions (v1 vs v2) into one claim.
- Confidence inflated by counting duplicate sources.
- Missing citations on critical assertions.
- Large result sets emitted as raw lists instead of grouped summaries.

## Composability
- Feeds venture-opportunity-dossier with validated evidence blocks.
- Accepts curated notes from knowledge-management as high-authority inputs.
- Supplies conflict-free claims to lead-research-brief for prospecting context.

_Adapted from: anthropics/knowledge-work-plugins (enterprise-search/skills/knowledge-synthesis)_
