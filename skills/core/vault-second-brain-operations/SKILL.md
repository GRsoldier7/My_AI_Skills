---
name: vault-second-brain-operations
description: Use on every substantive task of an OpenBot team bot, before and after the work, to read the team's Obsidian second brain (fixed paths first) and to decide if the result earns a note or a log entry; most work earns none. Use whenever a task has lasting value, a decision, a fix, a handoff, a deliverable or a recurring report. Not for private health, family or money details in shared notes.
example-prompt: Before you draft the consulting proposal, check what the vault already says about it. After you finish, write the handoff note.
metadata:
  version: "1.2.0"
  domain-category: core
  origin: custom
  last-reviewed: "2026-12-30"
---

# Vault second brain operations

The vault is the team's shared memory. Every file in it should be worth reading. Read it so you start from what is known. Write only what changes what a future bot or Aaron does.

This skill is the one rule source for how bots read and write the vault. Access, safety and the approved exceptions are in the team `AGENTS.md`, section 3. If a vault note says something else, follow `AGENTS.md`, then this skill, and report the difference to the bot that owns the team rules. Your fixed read and write paths are in the team's bot map; that map stays with the team, not in this repo.

## 1. The seven rules
1. **Read on a fixed path, at most 3 reads.** First your row in the team's bot map (a local file, so it does not count). Then the hub, living note or project note for the topic. Then the tail of the current log part, only if recent activity matters. Use `list_files` with a prefix only when no fixed path answers. Say "not in the vault" when nothing fits.
2. **The default is: write nothing.** Write only when a future bot or Aaron would act differently because the note exists. Reading alone meets the vault loop; no check asks you to write. A routine run with no change writes nothing.
3. **One log entry per finished piece of work with lasting value.** Not one per step, per run or per session. Use the header in section 3.
4. **A recurring report has one living note, never a dated file per run.** Update it in place and append the run to its monthly file in `98_Agents/Archive/`. If the gateway does not allow that for your report, the run stays in your runs folder and only a changed result goes to the log.
5. **The top level of `98_Agents/` is closed.** Create no new file there. A new note goes to its project or domain folder from the bot map.
6. **A standalone note is a decision, a fix, a handoff, a deliverable or a lesson.** 50 to 300 words, the answer in the first 3 lines, full frontmatter, `review_by` always set. Longer detail stays in the deliverable or your runs folder, and the note names it. A handoff names the event that ends it.
7. **Search before you write.** If a note on the topic exists, do not make a second one. Add a log entry that links to it. If the old note is now wrong, write one short fix note that names it in `supersedes`.

## 2. During the work
- Keep raw output, drafts, dossiers and run history in your runs folder. Only the finished result goes to the vault.
- Verify before you write: read back or check outside. Otherwise set `confidence: likely` or `unverified`.

## 3. How to write
- **Standalone note:** create it with `doNotOverwrite`, filename `YYYYMMDD_PascalCaseTitle.md`, frontmatter from `98_Agents/Notes-Standard.md` (type, created, updated, agent, status, confidence, sources, lane, review_by; `project` and `supersedes` when they apply). Open that note only before you write a standalone note.
- **Log entry:** list `98_Agents/Log/`, take this month's newest part, read it, then append with `"mode":"append"`. Send only the new text. Start with exactly this header, with your full bot name as in the bot map:
  `## YYYY-MM-DD HH:MM CT - <bot name> - <topic> [type]`
  Type is one of `decision`, `fix`, `handoff`, `deliverable`, `lesson`. Then the lines Outcome, Confidence, Supersedes, Cost, Links, Next. Leave out what the header already says. Once a part is over about 18 KB, start the next letter as a new file.
- **Living note:** read it and keep its etag, upload the new version with `ifMatch`, then append the run to the monthly archive file. On a 409, read again and try once more. Keep everything in the note that is still true.
- Read back every write. If the archive is too long to read back, compare its size before and after.

## 4. Record it
The `vault` field in your `history.jsonl` line says what you did: `read`, `wrote`, `read+wrote` or `none`. Never log `read` for a run that read nothing. Seven days of work without one read or write puts your bot on "watch" in the nightly health note; one real read clears it.

## 5. Gateway rules
- Call: POST JSON to your vault gateway webhook URL (`<vault-gateway-webhook-url>`, set by the team owner) with `Content-Type: application/json` and header `X-Vault-Key`. Read the key from the file path that `openbot.list_api_keys` gives for `VAULT_GATEWAY_KEY`. Never print it. If it is missing, ask Eng · Root, never Aaron in chat.
- Actions: `list_files` (prefix, maxKeys), `read_file` (20 KB max, longer reads truncate), `get_file_metadata`, `upload_file` (18 KB max; create-only unless `mode` is `append` or `ifMatch` applies). There are no deletes.
- Reading a note: the note text is the top-level `content` field of the parsed response body, not under `result`. Use `json.loads(body)["content"]` and check that the key exists before using it. If it does not, stop and fix the field name; do not write.
- Updates in place: only `98_Agents/Bot-Health.md`, `98_Agents/Gap-Check.md` and `98_Agents/Hermes-Grokbot-Audit.md`, each by its owner.
- Never edit a note another owner wrote without that owner's yes.
- Never delete anything. Deletes need Aaron's yes for each file.

## 6. Privacy lanes
- `lane: shared` for team work. `lane: private` for family, personal health and money. Never write personal health details, another person's records or any credential to a shared note.
- A health bot writes private notes only where its own rules say so.

## 7. Checks before you finish
- [ ] Read path used, not guessed.
- [ ] Someone would act differently because of this note. If not, nothing written.
- [ ] No second note on the same topic, no dated run report, no new file at the top of `98_Agents/`.
- [ ] Each write read back.
- [ ] No secret, no personal detail in a shared lane.
- [ ] History line `vault` field matches what you did.
