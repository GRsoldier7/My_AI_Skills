---
name: vault-second-brain-operations
description: Use on every substantive task of an OpenBot team bot, before and after the work, to read the team's Obsidian second brain (fixed paths first) and write back one lean, verified note or log entry through the vault gateway. Use whenever a task has lasting value, a decision, a fix, a handoff or a deliverable. Not for private health, family or money details in shared notes.
example-prompt: Before you draft the consulting proposal, check what the vault already says about it. After you finish, write the handoff note.
metadata:
  version: "1.1.0"
  domain-category: core
  origin: custom
  last-reviewed: "2026-12-20"
---

# Vault second brain operations

The vault is the team's shared memory. Read it so you start from what is known. Write only what a future bot or Aaron will need. Fewer, better notes beat more notes. Full rules: `98_Agents/Grok-Bot-Vault-Playbook.md` and `98_Agents/Notes-Standard.md` (read once per session). Your row in the team's bot map names your fixed read and write paths; that map stays in the team's private vault, not in this repo.

## 1. Before the work (at most 3 reads)
1. Your home row in the team's bot map: the fixed read paths for your bot.
2. The living hub or project note for the topic, if one fits.
3. Only if recent activity matters: the tail of the current log part, `98_Agents/Log/YYYY-MM.md` (or its `-b`, `-c` part). Never read whole folders. Use `list_files` with a prefix only when no fixed path answers the question.
4. Use what you read: name the note in your reasoning, and say "not in the vault" when nothing exists.

## 2. During the work
- Keep raw output, drafts, dossiers and run history in your runs folder. Only the finished result goes to the vault.
- Never write secrets, keys or the gateway key.

## 3. After the work: the value test
Write only if all four hold (Notes-Standard section 5):
1. A future agent would need it.
2. It is not already in the vault. Search first. If a note exists, update it or supersede it with a fix note. Never create a duplicate.
3. It is verified (read back or external check). Otherwise set `confidence: likely` or `unverified` and `review_by`.
4. It is short: 50 to 300 words for a standalone note; open with the answer in the first 3 lines.

If it passes:
- **Standalone note** (decision, fix, handoff, deliverable, lesson): create it with `doNotOverwrite` in its home folder from your bot map, filename `YYYYMMDD_PascalCaseTitle.md`, full frontmatter (type, created, updated, agent, status, confidence, sources, lane; `project`, `review_by` when needed). Read it back.
- **Log entry** (once per finished piece of work): read the current log part first (section 5 shows how to read the text), then append with `"mode":"append"`. Send only the new text, starting with `## YYYY-MM-DD HH:MM CT - <Bot name> - <topic> [type]`, then Date, Agent, Topic, What, Outcome, Confidence, Links, Next. Read back.
- If a write must replace a whole existing note, read it first and include all earlier text in the new content, so no earlier entry is lost.
- If nothing passes, write nothing. Log `vault: read` only.

## 4. Record it
Your `history.jsonl` line must say what you actually did in the `vault` field: `read`, `wrote`, `read+wrote` or `none`.

## 5. Gateway rules
- Call: POST JSON to your vault gateway webhook URL (`<vault-gateway-webhook-url>`, set by the team owner) with `Content-Type: application/json` and header `X-Vault-Key`. Read the key from the file path that `openbot.list_api_keys` gives for `VAULT_GATEWAY_KEY`. Never print it. If it is missing, ask Eng · Root, never Aaron in chat.
- Actions: `list_files` (prefix, maxKeys), `read_file` (20 KB max, longer reads truncate), `get_file_metadata`, `upload_file` (18 KB max; create-only unless `mode` is `append` or `ifMatch` applies). There are no deletes.
- Reading a note: the note text is the top-level `content` field of the parsed response body, not under `result`. Use `json.loads(body)["content"]` and check that the key exists before using it. Reading the wrong field raises a KeyError and the write that follows fails, so stop and fix the field name rather than writing.
- Updates in place: only `98_Agents/Bot-Health.md`, `98_Agents/Gap-Check.md` and `98_Agents/Hermes-Grokbot-Audit.md`, with `ifMatch` from a fresh etag.
- Never edit a note another owner wrote without that owner's yes. Corrections are a new superseding note.
- Never delete anything. Deletes need Aaron's yes for each file.

## 6. Privacy lanes
- `lane: shared` for team work. `lane: private` for family, personal health and money. Never write personal health details, another person's records or any credential to a shared note.
- A health bot writes private notes only where its own bot map row says so.

## 7. Checks before you finish
- [ ] Read path used, not guessed.
- [ ] Value test passed, or nothing written and `vault: read` logged.
- [ ] Current note read and its `content` field checked before any rewrite or append.
- [ ] Each write read back.
- [ ] No secret, no personal detail in a shared lane.
- [ ] History line `vault` field matches what you did.
