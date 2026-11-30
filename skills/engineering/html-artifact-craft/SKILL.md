---
name: html-artifact-craft
description: >-
  Use when producing a single-file, self-contained HTML artifact for agents or end users. Outputs a disk-shareable HTML file with inline CSS and JS, no CDN by default, print and dark-mode support, WCAG 2.2 AA accessibility, and Core Web Vitals care when the file is served. Apply MCP Apps rules only when the deliverable is an MCP App. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-11-29"
  adjacent-skills: ce-frontend-design, enterprise-web-artifacts, frontend-slides, canvas, artifact-qa-checklist, agent-artifact-standards-watch
  review-trigger: "A WCAG 2.2, MCP Apps, or Core Web Vitals change recorded by agent-artifact-standards-watch."
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

## Guardrails

- Artifact must be a single `.html` file; no external requests to CDNs, fonts, analytics, or tracking domains unless Aaron explicitly approves each one.
- CSS and JavaScript inlined in `<style>` and `<script>` tags; no `<link>` or `<script src>` to remote resources.
- HTML5 required: `<!DOCTYPE html>`, `<html lang="en">` (or appropriate lang code), `<meta charset="utf-8">`.
- Charset, viewport, and security headers: `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`.
- Never invent client support or feature matrices; cite MCP Apps spec 2026-01-26 by name only if the deliverable is an MCP App.
- Run `artifact-qa-checklist` before ship. Exit code 0 passes; exit 1 fails; fix all FAILs before delivery.
- No secrets, private IPs, hostnames, lab paths, or email addresses in any artifact.

## Workflow

1. **Semantic HTML structure**: Use heading hierarchy with no skipped levels (h1 -> h2 -> h3, not h1 -> h3). One h1 per page. All text must be in semantic tags (p, li, dt, dd, etc.); avoid div-only layouts.
2. **Accessibility (WCAG 2.2 AA)**: Include alt text on all img tags (empty alt="" for decorative images). Keyboard-reachable controls: all buttons, links, inputs, selects are reachable via Tab. Visible focus indicator: `:focus`, `:focus-visible`, or outline on interactive elements. Sufficient contrast: dark text on light background (target 4.5:1 for normal text, 3:1 for large) or light text on dark background.
3. **Dark mode (prefers-color-scheme)**: Wrap dark-mode styles in `@media (prefers-color-scheme: dark) { }`. Provide high-contrast variables or explicit color pairs for text and background. Test in browser dark mode.
4. **Print CSS**: Include `@media print { }` block: hide navigation, preserve text hierarchy, set black text on white background, avoid background colors on text, enable page breaks on major sections.
5. **Data in JSON**: For data-heavy artifacts, embed JSON in `<script type="application/json" id="data">` and parse with vanilla JS. Fallback static content (table, list) must render if JS fails or is disabled.
6. **No-JS fallback**: Every interactive feature must have a static HTML equivalent visible or easily reachable without JavaScript. Never hide all content behind a JS framework.
7. **Core Web Vitals**: When served on the web, target 75th percentile: LCP 2.5s, INP 200ms, CLS 0.1. Locally, avoid layout shift (reserve space for images, avoid late font swaps), no long-running blocking scripts.
8. **MCP Apps (if applicable)**: Valid HTML5, default CSP respected (`default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' data:; connect-src 'none'`). Mime type `text/html;profile=mcp-app`, resource URI via `ui://`, tool link in `_meta.ui.resourceUri`, negotiate `io.modelcontextprotocol/ui`.
9. **Anti-slop checklist**: Avoid purple gradients, generic centered-card wallpaper, generic "Inter" typeface copy, or placeholder animations. If using an idea from anthropics/skills web-artifacts-builder, cite credit to that repo (Apache-2.0 LICENSE.txt, commit e4bb5d960d87126ff3b3a8af1a104b7db67560ba) only as attribution.
10. **Shareable from disk**: Artifact must work when opened as `file:///path/to/artifact.html` without server, without CORS errors, without external requests.

## Anti-patterns

- **External CDN or font request**: Loading Bootstrap, Tailwind CDN, Google Fonts, or analytics script. Use inline CSS; if a design system is required, ask Aaron first.
- **Generic purple-gradient or centered-card theme**: Zero-thought UI; signal low effort. Customize palette, layout, and typography to context.
- **Skipped heading levels**: h1 -> h2 -> h4 (skipping h3) breaks screen-reader outline. Use correct hierarchy.
- **Missing alt text or empty alt on meaningful images**: "image", "photo", "pic" or missing alt on data charts. Describe content or data purpose in alt.
- **No-JS content is hidden or inaccessible**: JS loads a React app, then falls back to blank screen. Always ship semantic HTML that works without script.
- **Hardcoded colors without dark-mode support**: Text is black, background is white; in dark mode, text disappears. Use CSS variables or @media queries.
- **Inline event handlers (onclick, onload)**: Use addEventListener or delegated event listeners; easier to maintain and CSP-friendly.

## Failure modes

- **Layout shift (CLS > 0.1)**: Missing `width` and `height` on images, late font swap, or dynamic ad insertion. Reserve space upfront.
- **Contrast check warns but passes numerically**: Automated tools may pass 4.5:1 but appear low-contrast in real use (small font, thin weight). Manually verify readability.
- **Print CSS hides content**: `display: none` in print media removes navigation but also removes important sections. Use `visibility: hidden` or `page-break` instead.
- **JSON data is malformed**: JSON in script tag is not valid HTML; browsers may not parse. Validate JSON before embedding; use `JSON.parse()` with try-catch.
- **Artifact fails artifact-qa-checklist on external request**: Script detects hidden analytics pixel or font request. Audit all CSS and inline scripts for fetch, XHR, or img tags pointing off-domain.

## Composability

- **ce-frontend-design**: Owns design system guidance (color, typography, spacing); informs dark-mode and contrast choices in this skill.
- **enterprise-web-artifacts**: May request enterprise-specific layouts or branding; this skill delivers single-file HTML implementation.
- **frontend-slides**: Produces slide decks as single-file HTML; uses this skill's accessibility and print-CSS patterns.
- **canvas**: Cursor Page skill for Pages in the Library. Do not restate Page syntax. This skill covers self-contained HTML files, not Cursor Pages.
- **artifact-qa-checklist**: Provides validation script; run before every artifact delivery.
- **agent-artifact-standards-watch**: Tracks WCAG 2.2, Core Web Vitals, and MCP Apps specs; flags breaking changes.

_Drafted new. Official sources dated 2026-11-29: W3C TR/WCAG22, web.dev/articles/vitals (updated 2024-10-31), MCP Apps spec 2026-01-26. Ideas credited: anthropics/skills web-artifacts-builder (Apache-2.0 LICENSE.txt, e4bb5d960d87126ff3b3a8af1a104b7db67560ba) for single-file bundle and anti-slop warnings. Adjacent: ce-frontend-design, enterprise-web-artifacts, frontend-slides, canvas. No wording copied._
