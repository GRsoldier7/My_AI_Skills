---
name: markdown-native-agent-files
description: >-
  Use when authoring or reviewing agent-ready documentation: SKILL.md, AGENTS.md, llms.txt, Markdown twins with content negotiation, auth.md, and portable instruction templates. Produces spec-aligned, discoverable, hand-validated Markdown bundles. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-11-29"
  adjacent-skills: seo-agentic, portable-ai-instructions, agent-native-architecture, agent-artifact-standards-watch
  review-trigger: "A change to the agentskills.io specification, agents.md, llmstxt.org, workos/auth.md, or a status change recorded by agent-artifact-standards-watch."
  origin: custom
  origin-path: none
  origin-sha: none
  license: none
---

## Guardrails

- Every SKILL.md must open with `---` on line 1, then YAML frontmatter, then a closing `---` before the Markdown body.
- SKILL.md `name` field must match the parent directory name: lowercase, a-z 0-9 hyphen only, no leading/trailing/consecutive hyphens, 1-64 chars.
- SKILL.md `description` must start with "Use when", specify trigger and keywords, then state what it produces, then end with "Drafts only." Total 1-1024 chars.
- Metadata `last-reviewed` date in YYYY-MM-DD format; use source fetch date (2026-11-29) for new skills.
- Never commit secrets, private hostnames, IPs, lab paths, client names, or email addresses.
- Validate before shipping with `skills-ref validate ./<skill-dir>`.
- Cross-reference adjacent skills by name only; do not restate their workflows.

## Workflow

1. **SKILL.md authoring**: Open `---`, add required frontmatter (name, description, metadata), close `---`, then add sections: Guardrails, Workflow, Anti-patterns (minimum 3 named items), Failure modes, Composability, single-line credits footer. Target 90-140 lines total (hard cap 150); front matter counts toward the line limit.
2. **SKILL.md description rule**: "Use when <trigger and keywords>. <what it produces>. Drafts only." Example: "Use when defining tooling standards for a multi-agent fleet. Produces a versioned policy matrix and validation suite. Drafts only."
3. **AGENTS.md placement**: Root of repo; optional copies in packages (nearest wins). Include build, test, and convention commands for coding agents. Cite the Linux Foundation AAIF announcement (2025-12-09, https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation).
4. **llms.txt authoring**: H1 title, optional blockquote, optional `Base URL:` line, optional blocks using H3+ only (H1 is the title; H2 starts file-list sections). H2 sections list Markdown files with links and optional `: notes`. There is no formal line cap for llms.txt; keep it small enough to scan.
5. **llms-full.txt variant**: Inline all content from llms.txt links; remain readable in one pass. Publish both twins.
6. **Markdown twins and content negotiation**: Create `.md` extension variant or add `.md` to extensionless URLs (`index.html.md` or `index.md`). Serve both with `Content-Type: text/markdown` when client sends `Accept: text/markdown`. Always return `Vary: Accept` header. Use `<link rel="alternate" type="text/markdown">` or HTTP `Link:` header to advertise twin.
7. **auth.md checklist**: Host at `https://service.example.com/auth.md`. Order: Discover (PRM, then `/.well-known/oauth-authorization-server` with `agent_auth` metadata) -> Pick auth method (identity_assertion, service_auth, or anonymous) -> Register at `POST /agent/identity` -> Claim if needed (RFC 8628-style) -> Exchange at `POST /oauth2/token` -> Use token -> Handle revoke. Provide curl checks for each step.
8. **Portable instruction templates**: Defer GEMINI.md, CLAUDE.md, .cursorrules, copilot-instructions.md to the portable-ai-instructions skill.
9. **Progressive disclosure**: Ship SKILL.md summary (name + description, ~100 tokens) at agent startup. Full SKILL.md (under 5000 tokens, under 500 lines) on activation. Other files (scripts/, references/, assets/) on demand. One-level reference depth only.
10. **Validation commands** (replace example.com with the real origin): `skills-ref validate ./<skill-dir>`; `curl -sI https://example.com/llms.txt` (expect Markdown, not HTML); `curl -sI -H 'Accept: text/markdown' https://example.com/page` (when negotiation is on, expect `content-type` with `text/markdown` and `vary` with `Accept`); `curl -sI https://example.com/auth.md`. Recommend `rel="describedby"` from pages to the covering llms.txt.

## Anti-patterns

- **Missing opening fence**: SKILL.md must start with `---` on line 1; no preamble, no comments above.
- **Description omits "Use when"**: Descriptions must begin "Use when <trigger>", not "This skill", "Create", or "Manage".
- **Restatement of adjacent-skill workflows**: Cross-reference by name only; do not duplicate steps or examples from seo-agentic, portable-ai-instructions, or agent-native-architecture.
- **Invented frontmatter fields outside metadata**: Required top-level fields are name and description. Optional top-level fields follow agentskills.io (license, compatibility, metadata, allowed-tools). House keys such as domain-category live under metadata.
- **Line-count bloat**: Anti-patterns, Failure modes, and Composability sections must be terse. No repeated examples. Hard cap 150 lines total.
- **Markdown twin confusion**: Do not ship only HTML or only plain text; always offer negotiated Markdown twins when content exists.
- **auth.md copy-paste wording**: Do not reuse sample auth.md text from workos/auth.md repo; write your own checklist and curl examples.

## Failure modes

- **Validation fails on name mismatch**: Directory name `my-skill` but SKILL.md `name: my_skill` (underscore instead of hyphen) will fail `skills-ref validate`.
- **Description exceeds 1024 chars**: Agent startup summary cannot render; truncates mid-word or errors. Keep under 1024 chars; test in a mock agent UI.
- **Missing Composability section**: SKILL.md is incomplete for indexing and skill-chaining discovery. Required even if content is "None; this skill is standalone."
- **llms.txt heading misuse**: After the H1 title, do not use H1 again. Use H2 only to start file-list sections; use H3+ for extra guidance blocks.
- **Content-Type header missing or wrong**: Serving Markdown without `text/markdown` or `Vary: Accept` breaks content-negotiation clients. Clients fall back to HTML or error.
- **auth.md hosted at wrong URL**: Must be at service root, not `/docs/auth.md` or `/v1/auth.md`; discovery fails.

## Composability

- **seo-agentic**: Owns the site-level audit of llms.txt, Markdown delivery, and `Accept: text/markdown` behavior. Hand audits to that skill; this skill authors and reviews the files.
- **portable-ai-instructions**: Owns GEMINI.md, CLAUDE.md, .cursorrules templates; uses this skill's portable guidance.
- **agent-native-architecture**: Defines skill directory structure and packaging; this skill operationalizes the manifest (SKILL.md) pattern.
- **agent-artifact-standards-watch**: Tracks source URLs and status labels in references/standards-tracker.md; flags when a cited spec or threshold changes, triggering this skill's refresh.

_Drafted new. Official sources dated 2026-11-29: agentskills.io/specification, llmstxt.org (v2.1), agents.md, workos/auth.md (MIT, 3a61c3c08e7677681bbaa61786111adce4065424), agentnative.build/reference (Updated 2026-10-24). Adjacent: seo-agentic, portable-ai-instructions, agent-native-architecture. No wording copied._
