---
name: api-first-heavy-work
description: "Use when the task is to draft, analyze, research, write code, refactor, review architecture, build, or fix something: run that heavy work directly on the agent's own OpenCode or Claude provider, never a GPT/codex key or the retired scripts/llm.sh, and log metered token usage from the usage records with each log-run.sh call."
metadata:
  version: "2.1.0"
  domain-category: core
  last-reviewed: "2026-12-26"
---

# Provider-first heavy work

The canonical agent-os home is `agent-os/` (the team repo root); `imported/` trees are archives, so do not run or depend on them.

1. **Check the provider.** Heavy work runs on your own OpenCode or Claude provider model. Never use a GPT/codex key or model for team work. If your own provider is GPT/codex, stop and tell the owner, since changing a bot's provider or model is the owner's call.
2. **Shrink the material** with `rg`, `jq` and `tail` before reading it in. Never pull whole logs or host surveys into context.
3. **Do the work directly**, with the cheapest model variant that does it well. `scripts/llm.sh` is retired: do not call it, load key files for it, or keep a ledger for it. Box-timer and Grok-usage rules do not apply in OpenBot.
4. **If the result is weak**, retry on the same provider family with a better prompt or a stronger variant. After two retries, stop and report, so weak work is not shipped silently.
5. **Review** with one quality pass from a different model family on OpenCode/Claude, where one is available.
6. Load a coding plugin only for the one coding skill the task needs.

## History close-out

- Append only with `scripts/log-run.sh <slug> '<json>'`; it validates the line. Never write `history.jsonl` by hand or edit old lines.
- Every line needs `ts`, `task`, `status` (`ok`, `corrected` or `failed`), `user_feedback` (the owner's words, or `"none"`), `tokens_est` and `cost_est`.
- Before each `log-run.sh` call, take `tokens_est` (input + cache writes + output) from the `agent_usage_records` table in OpenBot's database (`openbot.db` in the OpenBot config folder), because hand estimates run far below metered use. Open it read-only (Python `sqlite3`, URI `file:<path to openbot.db>?mode=ro`), filter by your own `agent_id` and the task's `occurred_at` window, and read `tokens_json` and `model`.
- If the records give no figure, estimate (character/4) and add a `tokens_note` saying it is an estimate. Use `0` only with `"approval_record":true`.
- Use the real finish timestamp for `ts`, not a rounded or stale time.
- `cost_est` is a number under exactly that key. Use the metered cost, or estimate from the provider's list price per million tokens for the model used and add `"cost_basis":"estimate"`; note when the model is unpriced. Use 0 only together with `"no_paid_call":true`, and only when no model did the work (a box script); `log-run.sh` rejects a bare 0.
- Set `status` to `corrected` when the owner redirected, changed or rejected the result, and quote them in `user_feedback`. A `corrected` line also needs `corrected_by`: `"aaron"` when the owner redirected you, `"self"` when you caught your own error (then `user_feedback` is `"none"`), or the slug of the bot that caught it; `log-run.sh` rejects a `corrected` line without it. Plain approval stays `ok`.
- To fix an under-logged window, check the reported numbers against the usage records, then add one line for the whole window through `scripts/log-run.sh`, with status `corrected` and a `tokens_note` saying it replaces the old total. Correct only your own log.
- Check with `python3 scripts/history_closeout_check.py <history file>` and fix errors with appended correction lines, never edits to old lines.
- Close with `Shipped: <what> · Verified: <how> · Effect: <measured change, or "not measured: <why>">`.
