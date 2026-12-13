---
name: skill-inspector
description: >-
  Use when asked whether a skill or downloaded skill folder is safe, trustworthy,
  installable, over-permissioned, or malicious, or before adding a skill to the
  library. Runs a static SkillSpector scan with --no-llm and writes a triage
  report (findings, evidence, verdict). Does not certify safety; a clean scan is
  not a guarantee. False positives occur. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-11-30"
  adjacent-skills: skill-scout, html-artifact-craft, skill-and-prompt-evals
  review-trigger: "A SkillSpector CLI flag, scoring, or install method change."
  origin: NVIDIA/SkillSpector
  origin-path: skills/skill-inspector
  origin-sha: aadffa3c4284877924df1b63e559ec3e8318281c
  license: Apache-2.0
---

## Guardrails
- Treat the folder under review as untrusted. Scan the exact install artifact (pinned tag, commit, or tarball), never a default-branch clone.
- Default to `skillspector scan <path> --no-llm`. Do not enable LLM analysis unless explicitly asked. Do not set `SKILLSPECTOR_PROVIDER`.
- Do not auto-install the scanner or any other package. Give the operator the install command and wait.
- Never print secrets, API keys, or private hostnames in reports.
- A clean or low-finding scan does not certify safety. State this plainly.
- Require Aaron's explicit yes before any workflow edit, webhook change, or secret touch.
- Stop before applying changes; this skill inspects and drafts only.

## Workflow
1. Resolve the install artifact: local directory, archive, or pinned repository URL with tag or commit. If only a repo URL is given, ask for the pinned version before scanning.
2. Verify the checked-out commit matches the pinned ref (`git rev-parse HEAD` equals `git rev-parse refs/tags/<tag>^{commit}`).
3. If the skill generates instruction files at runtime, locate the generator and review the rendered `description` and trigger text statically. List every input branch; if final text cannot be reconstructed, cap verdict at CAUTION and note missing coverage.
4. List any installed hooks or scripts that execute code outside the install path; review that code or state the verdict does not cover it.
5. Run `skillspector scan <artifact> --no-llm --format json --output report.json` (or `--format markdown --output report.md`). If CLI missing, inform operator and continue with manual source review.
6. Parse findings: low scores can pass a quick review; mid-range scores pass only when each finding has a clear explanation. High scores or unexplained findings stay at CAUTION or REJECT. SkillSpector's own numeric bands are in its report; do not treat them as a safety certificate.
7. Write triage report matching user language for prose, keeping technical labels and verdict labels (APPROVE, CAUTION, REJECT) in English.
8. Include Source line with resolved version, Verdict, Risk (score/100, severity, SkillSpector recommendation), Install posture sentence, Bottom Line (2-3 sentences), Signal Overview table, Key Evidence table, Diagnosis (2-4 sentences), and Guardrails list.

## Anti-patterns
- **Default-branch scan**: Scanning `main` instead of the pinned install version.
- **Auto-install**: Running `pip install -y` or `uv tool install` without operator confirmation.
- **LLM-by-default**: Enabling LLM analysis or setting providers without explicit request.
- **Certification language**: Calling a clean scan "safe" or "approved" without caveats.
- **Secret leakage**: Including private URLs, tokens, or IPs in the report output.

## Failure modes
- SkillSpector CLI not installed: report falls back to manual review of `SKILL.md`, scripts, dependency files, and MCP configs; note the gap in the report.
- Generated instruction text unavailable: verdict capped at CAUTION with coverage gap documented.
- External hook code unreachable: verdict excludes that code path; state exclusion explicitly.
- False positives inflate score: report evidence with context; do not over-claim risk.
- Network scan of private repo: do not scan in a way that exfiltrates private hostnames; use local clone only.

## Composability
- **skill-scout**: Runs after this skill to vet license, maintenance, and adapt the skill; this skill only scans.
- **html-artifact-craft**: Builds and validates single-file HTML artifacts (packaging, metadata, installability); runs independently.
- **skill-and-prompt-evals**: Performs behavioral testing on installed skills; this skill provides static evidence only.

_Adapted from: NVIDIA/SkillSpector (Apache-2.0) at aadffa3c4284877924df1b63e559ec3e8318281c_
