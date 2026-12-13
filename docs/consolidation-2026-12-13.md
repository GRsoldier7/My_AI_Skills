# Skill consolidation, Dec 13, 2026

Five library skills became parts of three. Each source was read line by line; every section below names where its content now lives. The originals are in `archive/`.

## n8n-error-handling-official, n8n-public-api, n8n-workflow-lifecycle-official -> n8n-operations

| Source section | Now in |
| --- | --- |
| error-handling Guardrails (9) | SKILL.md Guardrails (merged) and `references/error-handling.md` Rules |
| error-handling Workflow (9 steps) | `references/error-handling.md` Workflow (9 steps) |
| error-handling Anti-patterns, Failure modes | SKILL.md and `references/error-handling.md` |
| public-api Guardrails (7), Workflow (6) | SKILL.md Guardrails and `references/public-api.md` (6 steps) |
| public-api Anti-patterns, Failure modes | SKILL.md and `references/public-api.md` |
| public-api `scripts/n8n_health.py`, tests, fixtures | `n8n-operations/scripts/` and `tests/` (copied unmodified; tests pass) |
| lifecycle Guardrails (8), PLAN/BUILD/VALIDATE/TEST/ORGANIZE/HANDOFF | SKILL.md Guardrails and `references/workflow-lifecycle.md` (all six stages, same checklists) |
| lifecycle Anti-patterns, Failure modes | SKILL.md and `references/workflow-lifecycle.md` |
| Composability notes | SKILL.md Composability; the shared guardrails now appear once instead of three times |

## artifact-qa-checklist -> html-artifact-craft (v2.0.0)

| Source section | Now in |
| --- | --- |
| Guardrails (run the script, exit codes, limits, no network) | html-artifact-craft Guardrails |
| Workflow checks 1-10 (size, external requests, lang, alt, headings, contrast, print, dark mode, default output) | html-artifact-craft step 11 |
| Anti-patterns, Failure modes | merged into the Anti-patterns and Failure modes lists |
| `scripts/check_html_artifact.py`, its test, `examples/sample-artifact.html` | `html-artifact-craft/scripts/` and `examples/` |

## bot-usage-cost-optimizer -> model-routing (v1.1)

| Source section | Now in |
| --- | --- |
| Workflow 1-6 (inventory, 80/20, classify, waste scan, ranked fixes, cost controls) | `references/usage-audit.md`, verbatim |
| Output template, Guardrails | `references/usage-audit.md`; the "Cost review" line added to the model-routing output |

## Checked after the merge

- `python3 scripts/generate-skill-registry.py --registry`, `python3 scripts/check-library.py`, `python3 scripts/lint-skills.py`: 0 FAIL each.
- `n8n-operations/tests/test_n8n_health.py` and `html-artifact-craft/scripts/test_check_html_artifact.py` pass from their new locations.

## Groups reviewed and left as separate skills

- `claims-guardrail-check`, `offer-and-pricing-review`, `consulting-tiered-proposal-sow`: a legal checklist, a pricing review, and a proposal document. They hand off to each other and share no content.
- `idea-triage-fit-score` and `venture-opportunity-dossier`: a lab-idea radar with a five-axis score, and a cited venture-evidence dossier with its own screens.
- `knowledge-synthesis` and `obsidian-second-brain-wiki`: fusing several sources into one brief, and reading a vault.
- `agent-artifact-standards-watch`: a monthly standards tracker that also serves the Markdown skills, so it is not only about HTML.
- `homelab-runbook-generator` and `homelab-decision-record`: the runbook and the decision record.
