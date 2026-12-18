# Credits

All text is in our own words. Both scripts and all tests were written from scratch.

| Source | Pinned commit | License | What we used |
| --- | --- | --- | --- |
| `skills/ab-test-setup` and `skills/analytics-tracking` in [TerminalSkills/skills](https://github.com/TerminalSkills/skills) | `7e76370418c652bea0e656b351cdc1644b446fee` | Apache License 2.0, Copyright 2025 Terminal Skills. Full text in `LICENSE-APACHE-2.0.txt` | The event plan, leads confirmed by the server, the split check, the cost of early looks, and the worked numbers our tests check against |
| `product-analytics-and-measurement` in [magnus919/agent-skills](https://github.com/magnus919/agent-skills) | `4cf51594457fdb9b0f3a9aa744638d6d75d36a8d` | MIT, Copyright (c) 2026 Magnus Hedemark | An owner, a decision and a quality check for every event |
| `skills/analytics` in [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | `913b9028f33948979784d5fe012f604d42eb9b7c` | MIT, Copyright (c) 2025 Corey Haines | What was seen kept apart from the guessed cause, and matching time windows |
| `skills/experiment-design` and `skills/usability-testing` in [rampstackco/claude-skills](https://github.com/rampstackco/claude-skills) | `9d281db6e7a5c4a0084ba89c91633a07f5f7e42b` | MIT, Copyright (c) 2026 RampStack Co. | The question "what would stop us from shipping this", and how to watch five to eight people |
| `conversion-optimization` in [wondelai/skills](https://github.com/wondelai/skills) | `436074a61568d7805e94607bdedec4a73784a6da` | MIT, Copyright (c) 2025 Wondel.ai sp. z o.o. | The reversible change with an undo trigger, and guardrails that are sized |
| "Flicker-free client-side A/B testing" in [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) | `f86bda736bdb4cf7391e097b74adb0c2c8b700d0` | [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) | `references/browser-test.md` |

MIT text with all holders is in `LICENSE`. None of these authors endorses this skill.

## What we changed

- Chrome guide (changes marked as CC BY 4.0 asks): shortened, reworded, new example code, browser support updated from MDN data, and added rules for counting, consent and search engines.
- New calculator: an exact test and a range that hold up at zero conversions, the smallest lift this traffic can show, and an undo trigger that allows for chance in both windows.
- New plan checker that works for any analytics tool. Google Analytics 4 limits are optional.
- Every plan ends in one verdict: test, do not test, or ship and watch.
- Left out: upstream code, statistics without a source, other testing methods, and vendor setup steps.
