# Credits

Adapted from the `ai-security-skills` plays in [OWASP/secure-agent-playbook](https://github.com/OWASP/secure-agent-playbook) at commit `65d4efd2cd0b081d52101e9708792b944e4ddebb`: agent security audit, MCP server review, prompt injection testing, and multi-agent threat model, plus the finding and report templates. Licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (full text in `LICENSE.md`). This adapted version is shared under the same licence. OWASP does not endorse it.

The prompt injection play upstream builds on the [Arcanum Prompt Injection Taxonomy](https://github.com/Arcanum-Sec/arc_pi_taxonomy) by Jason Haddix, Arcanum Information Security (CC BY 4.0).

## What we changed

- Five plays became one read-only check for OpenBot bots, in plain words.
- Added: the three dangers test, hard and soft stops, approval passed between bots, the order of fixes.
- Left out: attack and evasion recipes, live tests on working bots, and the compliance mappings.
