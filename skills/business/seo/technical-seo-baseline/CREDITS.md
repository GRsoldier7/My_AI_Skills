# Credits

The team's own skill, extended. The text is in our own words. No upstream code was copied. The MIT License text and the copyright lines of the MIT sources are in `LICENSE`. Sources read on 2026-12-16.

Kept from the earlier version: Adapted from AgriciDaniel/claude-seo (seo-technical), MIT; seo_baseline.py checks are original to this team.

## Sources with an MIT License

- [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) at commit `afa8da942115f2961fdbfa80807ea0b232ff6c00`, Copyright (c) 2026 Addy Osmani. Used `skills/core-web-vitals` and `skills/performance/references/MEASUREMENT.md`: the order of evidence, three runs with a median, and causes of layout shift and slow clicks.
- [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) at commit `913b9028f33948979784d5fe012f604d42eb9b7c`, Copyright (c) 2025 Corey Haines. Used `skills/ai-seo/references/agent-readiness.md`: the three basic checks, and the firewall as a gate of its own.
- [vercel/next.js](https://github.com/vercel/next.js) at commit `935e403d80d8515f5b2c68dc173a4d28a4cdd4a8`, Copyright (c) 2025 Vercel, Inc. Used the image documentation, `skills/next-bundle-optimizer` and `skills/next-performance`: image settings, and the rule that a build report is not browser proof.
- [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) at commit `f599db7b1f4dbc3208ae0991792fc4b52181290a`, Copyright (c) 2026 agricidaniel. Used `scripts/lighthouse_agentic.py`: the idea of reporting "X of N passed" instead of a score.

## Source with a CC-BY-4.0 license

- "Modern Web Guidance" guides `optimize-image-priority.md` and `identify-inp-causes.md` by Google, from [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) at commit `f86bda736bdb4cf7391e097b74adb0c2c8b700d0`, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Used in `references/page-speed.md`: image priority and the three parts of a slow click. Changed: reworded, shortened and put in tables.

## Read for facts and ideas only, nothing copied

- [ChromeDevTools/chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp) at commit `57eb74e3c917bbd9965a556230a962f35d92e49a`, BSD-3-Clause. `skills/debug-optimize-lcp`: four parts of LCP.
- [cloudflare/skills](https://github.com/cloudflare/skills) at commit `8ebf273daf72906e3f9b2cef5ec3c3e3e3fe7d96`, Apache-2.0. `skills/web-perf`: no fixes that save nothing.
- [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse) tags `v12.6.0`, `v12.8.2` and `v13.8.0`, Apache-2.0. The shape of the JSON report and how it counts passed checks.
- Documentation pages are linked where they are used in `references/`.

## What we changed

- `seo_baseline.py` is now in this folder and runs alone. Earlier it was named but missing. Its faults are covered by tests.
- New: `read_lighthouse.py`, `references/page-speed.md`, `references/agent-readiness.md` and `tests/`.
- Left out: scores, promised gains, vendor statistics, and llms.txt as a ranking factor.
