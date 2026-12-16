---
name: hermes-ui-ux
description: "Reusable UI/UX skill for agent-os: WCAG 2.2 AA hard gates, Core Web Vitals via web-perf (LCP <=1.8s, INP <=100ms, CLS <=0.05, Lighthouse >=99 desktop), complete UI states, streaming/SSE resilience, Tauri 2 / Electron desktop security hygiene (secrets in OS keychain, never in renderer), PR-only deploy, AGENTS.md s9/s10 compliance, and provider-first model use with a token cap. Merges frontend-design, frontend-excellence, and agent-os constraints."
license: MIT
prior_art:
  - https://github.com/practicalswan/agent-skills (MIT AND Apache-2.0)
  - https://github.com/ctxr-dev/skill-frontend-excellence (MIT)
  - https://github.com/cesarandreslopez/tauri-agent-tools (MIT)
  - https://github.com/siddh0102/MatrixOS (MIT)
  - https://github.com/ek33450505/cast-desktop (MIT)
  - https://github.com/CES-Ltd/TitanX (Apache-2.0)
metadata:
  version: "1.0.1"
  domain-category: grok-bot-team
  last-reviewed: "2026-12-15"
---

# hermes-ui-ux

Provenance: this skill also draws on two internal references, `My_AI_Skills/ce-frontend-design` and `My_AI_Skills/pm-metrics-dashboard`. They are not public repositories and carry no URL or license, so they are excluded from `prior_art` above and are local private references inside the `My_AI_Skills` repository (no public URL/license).

## When to use
- Building or refactoring any agent-os web/desktop surface: pages, components, dashboards, modals, forms, data tables, streaming UIs.
- Auditing Lighthouse, Core Web Vitals (`web-perf`), accessibility, or desktop security posture.
- Adding or reviewing Tauri 2 or Electron renderer/main-process boundaries.
- Enforcing zero secrets in the renderer and OS-keychain-only credential storage.
- Any task that calls an LLM during UI work: run it on your own OpenCode or Claude provider under a token cap set before the first call.

## Operational Decision Rubric
| Criterion | Weight | Hard Gate |
|---|---:|:---|
| Accessibility (WCAG 2.2 AA) | 25% | Yes |
| Core Web Vitals via `web-perf` (LCP/INP/CLS, Lighthouse) | 20% | Yes |
| Desktop security hygiene (Tauri 2 / Electron) | 20% | Yes |
| Complete UI states (loading/empty/error/success/disabled/skeleton/partial) | 15% | Yes |
| Streaming/SSE resilience (backpressure, reconnect, idempotency) | 10% | No |
| Visual coherence & motion (reduced-motion safe) | 10% | No |

Hard-gate thresholds (all must pass; weights apply only to ranking soft criteria):
- WCAG 2.2 AA: zero axe-core violations; contrast, target size, focus, and reduced-motion rules in Step 6.
- `web-perf`: LCP <=1.8s, INP <=100ms, CLS <=0.05, Lighthouse >=99 desktop (>=95 mobile; A11y/BP/SEO 100).
- Desktop security: no secrets in renderer, OS keychain only, minimal allowlisted IPC, enforced CSP.
- Complete states: every component renders all defined states.

Protect hard gates first. Record any justified exception inline as `// HERMES-EXCEPTION: <reason>` and cite it in the PR description. No exception is permitted for secrets-in-renderer.

## Steps
1. **Inventory**: List target surfaces, render strategy (SSG/SSR/CSR/islands), frameworks, Tauri/Electron version, and CSP baseline. Mark unknown versions as Unknown.
2. **Design mode**: Pick one primary: Product/workspace, Data/dashboard, Editorial, Commerce, Marketing, or Immersive (justified only). Note a secondary influence only if fit improves.
3. **Thesis**: Write a one-sentence visual thesis, content hierarchy, and an interaction thesis (only if motion is meaningful).
4. **Component audit**: Reuse existing design-system tokens/components. Document each new component with props, states, and a11y spec.
5. **State model**: Define all states per component: `loading`, `empty`, `error`, `success`, `disabled`, `skeleton`, `partial` (streaming). No happy-path-only components.
6. **Accessibility baseline (WCAG 2.2 AA, hard gate)**:
   - Semantic HTML first; ARIA only when semantics are insufficient.
   - Contrast 4.5:1 text, 3:1 non-text/large text.
   - Target size at least 24x24 CSS px (use 44x44 for frequent, risky, or touch actions).
   - Visible focus indicator, logical focus order, no traps; restore focus after dialogs/overlays.
   - Honor `prefers-reduced-motion`; never apply blanket `transition: none`.
   - Verify complex flows with a screen reader.
7. **Performance budgets (`web-perf`, hard gate)**:
   - LCP <=1.8s, INP <=100ms, CLS <=0.05; Lighthouse >=99 desktop, >=95 mobile; A11y/BP/SEO 100.
   - JS <=130 KB gz (desktop), CSS <=35 KB, <=2 font families / 4 weights.
   - Preload the LCP image with `fetchpriority=high` and `loading=eager`; defer non-critical JS/CSS.
   - Zero layout shift: reserve space for async content, fonts (`size-adjust`), consent banners, and skeletons.
8. **Streaming/SSE resilience**:
   - Exponential-backoff reconnect (cap 30s) with jitter.
   - Idempotent event keys; dedupe on replay.
   - Backpressure via `ReadableStream`/`TransformStream`.
   - Heartbeat ping (15s); detect stale streams and reconnect.
   - Abort `EventSource`/`fetch` on unmount.
   - Render `partial` state during streaming; never block the main thread (protects INP).
9. **Desktop security hygiene (Tauri 2 / Electron, hard gate)**:
   - Never place secrets, tokens, or API keys in the renderer process, bundle, localStorage, or IPC payloads returned to it.
   - Store credentials in the OS keychain (Keychain / Windows Credential Manager / Secret Service) via a Tauri keyring plugin or Electron `keytar`. Pin and verify the exact plugin/package name and version before use [UNVERIFIED: not confirmed in bundle].
   - Main process performs privileged operations only; expose a minimal IPC surface (Tauri `invoke` commands / Electron `ipcMain.handle`) with allowlisted channels and validated payloads.
   - Baseline CSP (tighten per app): `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' <explicit-api-origins>; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`. Do not use wildcard origins. Add `'unsafe-inline'` for styles only with a recorded `HERMES-EXCEPTION`.
   - Electron: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`. Tauri 2: enforce `app.security.csp` and grant only the minimum capabilities/permissions per window. Confirm exact config keys against current Tauri 2 docs [UNVERIFIED in bundle].
   - Forbid `eval`, `new Function`, and inline event handlers in the renderer.
10. **Responsive & adaptive**: Design from content/space, not device names. Test 320, 768, 1024, 1440 px and 4K. No horizontal scroll; respect safe-area insets.
11. **LLM calls (AGENTS.md s9/s10)**: Run model work on your own OpenCode or Claude provider, under a token cap set before the first call. Never a GPT/codex model, never the retired `scripts/llm.sh`, no untracked model usage. Never pass keychain secrets into prompts. Consult AGENTS.md s9 and s10 directly for exact rules; this skill does not restate them [exact text not in bundle].
12. **Verification evidence**: Capture Lighthouse CI JSON, axe-core JSON, `web-vitals` field data, dependency audit output (`cargo audit` / `npm audit` or `pnpm audit`), and the full IPC surface list. Attach to the PR.

## Verify
- Lint, typecheck, and tests pass (`pnpm lint && pnpm typecheck && pnpm test`; substitute the repo's actual runner if not pnpm [UNVERIFIED]).
- Lighthouse CI desktop: Performance >=99, A11y/BP/SEO 100; mobile Performance >=95.
- axe-core: zero violations against WCAG 2.2 AA.
- `web-perf`: LCP <=1.8s, INP <=100ms, CLS <=0.05 (lab plus 75th-percentile field where available).
- Every component state (loading, empty, error, success, disabled, skeleton, partial) is rendered in visual-regression or component tests.
- Streaming test: drop network, confirm auto-reconnect with backoff, state resumes, and no duplicate events are applied.
- Tauri: build succeeds and `cargo audit` is clean. Electron: `npm audit` is clean and the build/signing step passes.
- CSP in report-only mode shows zero violations in staging.
- Secrets scan (for example `trufflehog` or `ggshield`) returns zero findings in the renderer bundle and repo.
- Model token use is recorded in the history line and is within the cap.

## Safety
- **PR-only deploy**: All changes land via pull request. No direct pushes to `main`. No live deploys from this skill; it produces artifacts and PRs only, and deployment is a separate gated pipeline.
- **No secrets in repo or renderer**: OS keychain only; `.env*.local` gitignored. Do not invent or paste credentials; if one is needed, request it be provisioned out-of-band.
- **AGENTS.md s9 and s10**: Comply with both. All model work is provider-first (OpenCode or Claude, never GPT/codex) under a token cap; stop the task if the cap is unset or used up.
- **Dependency hygiene**: Pin exact versions; audit with zero high/critical findings before merge.
- **Rollback**: Every PR includes a revert plan (single-commit revert or feature-flag kill-switch).
- **Evidence labeling**: Anything not directly confirmed against the repo or official docs must be marked [UNVERIFIED] or Unknown in the PR; do not present assumptions as fact.
