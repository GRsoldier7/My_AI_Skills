---
name: api-first-heavy-work
description: "Use when the task is to draft, analyze, research, write code, refactor, review architecture, build, or fix something: run that heavy work directly on the agent's own OpenCode or Claude provider, never a GPT/codex key or the retired scripts/llm.sh, and log real token usage."
metadata:
  version: "2.0.0"
  domain-category: grok-bot-team
  last-reviewed: "2026-12-15"
---

# Provider-first heavy work

The canonical agent-os home is `/data/OpenBot/Shared/agent-os/`; `imported/` trees are archives, so do not run or depend on them.

1. **Check the provider.** Heavy work runs on your own OpenCode or Claude provider model. Never use a GPT/codex key or model for team work. If your own provider is GPT/codex, stop and tell the owner, since changing a bot's provider or model is the owner's call.
2. **Shrink the material** with `rg`, `jq` and `tail` before reading it in. Never pull whole logs or host surveys into context.
3. **Do the work directly**, with the cheapest model variant that does it well. `scripts/llm.sh` is retired: do not call it, load key files for it, or keep a ledger for it. Box-timer and Grok-usage rules do not apply in OpenBot.
4. **If the result is weak**, retry on the same provider family with a better prompt or a stronger variant. After two retries, stop and report, so weak work is not shipped silently.
5. **Review** with one quality pass from a different model family on OpenCode/Claude, where one is available.
6. Load a coding plugin only for the one coding skill the task needs.

## History close-out

- Append only with `scripts/log-run.sh <slug> '<json>'`; it validates the line. Never write `history.jsonl` by hand or edit old lines.
- `tokens_est` is the provider usage (`total_tokens`) for the task, or (input+output characters)/4 when no usage figure is available. `0` only with `"approval_record":true`.
- `cost_est` is a number under exactly that key; use 0 when no paid call was made.
- Set `status` to `corrected` when the owner redirected, changed or rejected the result, and quote them in `user_feedback`. Plain approval stays `ok`.
- Check with `python3 scripts/history_closeout_check.py <history file>` and fix errors with appended correction lines.
- Close with `Shipped: <what> · Verified: <how> · Effect: <measured change, or "not measured: <why>">`.
