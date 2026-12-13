---
name: artifact-qa-checklist
description: >-
  Use when checking a single-file HTML artifact before delivery. Runs a
  bundled stdlib script that reports PASS, FAIL, or WARN for size, external
  requests, lang, alt text, heading order, contrast hints, print CSS, and
  dark-mode media queries. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-11-29"
  adjacent-skills: html-artifact-craft, enterprise-web-artifacts
  review-trigger: "A change to the bundled checker, or a WCAG 2.2 or Core Web Vitals change recorded by agent-artifact-standards-watch."
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

## Guardrails

- Run the bundled script; do not reimplement the checks in prose.
- Exit 0: no FAIL (WARN is allowed). Exit 1: at least one FAIL. Exit 2: usage or IO error.
- The script is a first-pass static filter. It does not prove WCAG 2.2 conformance, field Core Web Vitals, or screen-reader quality.
- No network: the script must not fetch URLs.
- Do not restate html-artifact-craft design guidance.

## Workflow

1. Run `python3 scripts/check_html_artifact.py FILE.html`. Optional flags: `--json` and `--max-bytes N` (default 1000000).
2. Size: FAIL if the file is larger than `--max-bytes`.
3. External requests: FAIL if HTML or CSS references `http(s)` URLs for `script src`, stylesheet `link`, `img src`, `iframe src`, `@import`, or `url()` in CSS (fonts and backgrounds included). `data:` and same-file fragments are allowed. A normal `<a href="https://...">` is WARN, not FAIL.
4. `lang`: FAIL if `<html>` lacks a non-empty `lang`.
5. Alt text: FAIL if an `<img>` is missing the `alt` attribute. Empty `alt` is PASS and is noted as decorative.
6. Heading order: FAIL if levels skip (h1 then h3). WARN if there is no h1.
7. Contrast hints: WARN if a style rule sets `color` or `background-color` without the other. This is a hint, not a WCAG proof. Never claim AA certification from this check.
8. Print CSS: FAIL if no `@media print` appears in a style tag.
9. Dark mode: FAIL if no `prefers-color-scheme` appears in a style tag.
10. Default output is a human summary. `--json` prints a machine report with `checks`. Fix every FAIL before delivery. Hand remaining WARN items and unproven accessibility to a human review.

## Anti-patterns

- **WCAG conformance claim**: Do not report "WCAG 2.2 AA compliant" from this script.
- **Treating WARN as FAIL or ignoring FAIL**: Exit 0 allows WARN; CI must fail on exit 1.
- **Fetching external CSS**: The script does not retrieve remote stylesheets. External stylesheet links already FAIL the external-request check.
- **Invented CLI flags**: The shipped flags are `--json` and `--max-bytes` only.
- **Hardcoded paths**: Pass the artifact path as the CLI argument.

## Failure modes

- **Unreadable file**: Exit 2 and report the IO error.
- **Runtime-injected CSS or alt text**: Static analysis of the source will miss values inserted only by JavaScript.
- **Unparseable colors**: The contrast hint does not compute luminance and does not certify contrast.
- **Empty media blocks**: A present `@media print` or `prefers-color-scheme` string passes the structural check even if the block is weak; review it by hand.
- **Shareable links look like "external requests"**: Anchor hrefs are WARN only.

## Composability

- **html-artifact-craft**: Primary producer. Run this checklist before delivery.
- **enterprise-web-artifacts**: Use for a self-contained HTML snapshot; host choice stays with that skill.
- Do not restate craft design guidance. See html-artifact-craft for structure, dark mode, print CSS, and the data-in-JSON pattern.

_Drafted new, original stdlib script. Adjacent: html-artifact-craft, enterprise-web-artifacts. No wording copied._
