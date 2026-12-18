# Retired skills

This folder holds skills retired from the library so the files stay in git and are not scanned or counted.

On 2026-11-26 Aaron approved retiring engineering/git-commit-push-pr in the same pull request that added n8n-debugging-official, to stay at the library soft cap of 240.

The retired skill now lives at archive/git-commit-push-pr/ (moved from skills/engineering/git-commit-push-pr/). It is not in registry/curation.json review or deprecated lists, and it is not in scripts/lint-config.json vendored_paths, because those lists require a SKILL.md under a live library path.

Reason it was on the review list: its optional capture path names ce-demo-reel, which this library does not ship. Prefer git-commit and ce-pr-description with supplied evidence.

To restore it, move the folder back under skills/engineering/, put it back on the review or optional list and vendored_paths, and regenerate the registry.

On 2026-11-26 Aaron approved retiring core/polychronos-team in the same pull request that added history-signal-check, to stay at the library soft cap of 240.

The retired skill now lives at archive/polychronos-team/ (moved from skills/core/polychronos-team/). It is not in registry/curation.json review or deprecated lists, because those lists require a SKILL.md under a live library path.

Reason it was on the review list: broad team trigger overlaps parallel-execution-strategist and the existing project router. No agent index listed it.

To restore it, move the folder back under skills/core/, put it back on the review or optional list, and regenerate the registry.

On 2026-11-26 Aaron approved retiring the six skills below in the same pull request that added offer-and-pricing-review, competitor-value-prop-scan, lead-magnet-spec, retention-loop-design, claims-guardrail-check, and case-study-draft, to stay at the library soft cap of 240.

Each retired skill now lives under archive/<name>/ and is not in registry/curation.json review, core, or deprecated lists. Vendored paths for grilling and lfg were removed from scripts/lint-config.json, because those lists require a SKILL.md under a live library path. Nothing was deleted.

| Retired skill | Moved from | Why it was retired |
|---|---|---|
| pricing-strategist | skills/strategy/pricing-strategist/ | High overlap with the new offer-and-pricing-review skill; no history mentions. |
| grilling | skills/aarons-latest/grilling/ | Status review (overlaps grill-me); no history mentions. |
| apex-mode | skills/core/apex-mode/ | Status review (broad maximum-stack trigger); no history mentions. |
| organize-project | skills/core/organize-project/ | Status review (overlaps directory-cleanup and file-organizer); no history mentions. |
| wrapitup | skills/core/wrapitup/ | Status review (likely duplicate of wrapup); no history mentions. |
| lfg | skills/engineering/lfg/ | Status review (overlaps ce-work/ce-plan); no history mentions. |

To restore one, move its folder back under its original live path, put it back on the matching core, optional, or review list (and vendored_paths if it was vendored), and regenerate the registry.

On 2026-12-04 Aaron approved ("Follow your recommendations") the usage-audit consolidation below, from the dual GPT and Claude review of 2026-12-04. Each merged-away skill lives under archive/<name>/ and its content survives in the target skill. A coverage diff for every merge is in the pull request body. Nothing was deleted.

| Merged-away skill | Moved from | Merged into | Notes |
|---|---|---|---|
| mcp-builder | skills/engineering/mcp-builder/ | mcp-server-builder | Full guide, four reference docs, evaluation scripts and LICENSE.txt (Apache-2.0) now live under skills/engineering/mcp-server-builder/references/mcp-builder/. SKILL.md was renamed GUIDE.md there so it is not discovered as a nested skill. |
| obsidian-automation-architect | skills/engineering/obsidian-automation-architect/ | obsidian-vault-architect | Appended as the Automation and Integrations part. The hard-coded Windows vault path became OBSIDIAN_VAULT_PATH. |
| brainstorm-ideas-existing | skills/product/pm-brainstorm-ideas-existing/ | brainstorm-ideas (Mode A) | |
| brainstorm-ideas-new | skills/product/pm-brainstorm-ideas-new/ | brainstorm-ideas (Mode B) | |
| brainstorm-experiments-existing | skills/product/pm-brainstorm-experiments-existing/ | brainstorm-experiments (Mode A) | |
| brainstorm-experiments-new | skills/product/pm-brainstorm-experiments-new/ | brainstorm-experiments (Mode B, pretotypes and XYZ hypotheses) | |
| identify-assumptions-existing | skills/product/pm-identify-assumptions-existing/ | identify-assumptions (Mode A) | |
| identify-assumptions-new | skills/product/pm-identify-assumptions-new/ | identify-assumptions (Mode B) | |
| value-prop-statements | skills/product/pm-value-prop-statements/ | value-proposition (Mode 2, channel copy) | |

The vendored path for mcp-builder was removed from scripts/lint-config.json, because that list requires a SKILL.md under a live library path. The dependabot pip directory now points at the moved evaluation scripts.

To restore one, move its folder back under its original live path, put it back on any review or vendored list, and regenerate the registry.

## Consolidation of Dec 13, 2026

| Merged-away skill | Moved from | Merged into | Notes |
|---|---|---|---|
| n8n-error-handling-official | skills/engineering/n8n-error-handling-official/ | n8n-operations | HARDEN mode: `references/error-handling.md`. |
| n8n-public-api | skills/engineering/n8n-public-api/ | n8n-operations | INSPECT mode: `references/public-api.md`, plus `scripts/n8n_health.py`, its tests and fixtures, LICENSE and NOTICE. |
| n8n-workflow-lifecycle-official | skills/engineering/n8n-workflow-lifecycle-official/ | n8n-operations | LIFECYCLE mode: `references/workflow-lifecycle.md`. |
| artifact-qa-checklist | skills/engineering/artifact-qa-checklist/ | html-artifact-craft | Step 11 and the guardrails; the checker, its tests and the sample moved to `scripts/` and `examples/`. |
| bot-usage-cost-optimizer | skills/core/bot-usage-cost-optimizer/ | model-routing | `references/usage-audit.md` and the "Routine and fleet cost review" section. |

The coverage diff for each merge is in `docs/consolidation-2026-12-13.md`.

On 2026-12-16 one third-party skill was added straight to this folder as a backup. It was never live in this library, so there is no earlier path to restore it to.

| Backed-up skill | Source | License | Why it is here and not in skills/ |
|---|---|---|---|
| frontend-design-xobotyi | xobotyi/cc-foundry at a9fdff3e3ec6a3e5b8c8a6d2f3f9e7bbc4f408a4, plugins/frontend/skills/frontend-design (the .dev/ folder is left out) | MIT, LICENSE in the folder | Its built-in name is frontend-design, which skills/engineering/ce-frontend-design already uses. The checker treats two skills with one name as a failure, and third-party files stay byte-identical, so it cannot be renamed. |

To make it live, replace ce-frontend-design with it, or adapt it under a new name with credit to the source.
