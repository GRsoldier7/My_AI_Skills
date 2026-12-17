---
name: evidence-before-claims
description: Use when about to claim anything is done, fixed, passing, live, sent, or verified; before sending a report, proposal, audit, or handoff; before quoting a file or web source; before stating another bot's state or that a routine ran; or right before an action that needs the owner's yes (send, publish, merge, delete, pay, install, change access), to check that the yes matches that exact action.
metadata:
  version: "1.1.0"
  domain-category: grok-bot-team
  last-reviewed: "2026-12-16"
---

# Evidence Before Claims

No claim without evidence gathered in this run. A fact you cite must trace to a source you opened in this run.

## The gate

Run before every completion claim, report, proposal, audit, handoff, or quote:

1. IDENTIFY the command or source that proves the claim.
2. RUN or OPEN it now, in full. A prior run does not count.
3. READ the whole output: exit code, failure counts, the actual text.
4. COMPARE: does it confirm the claim exactly?
5. YES: state the claim with the evidence. NO: state the real status with the evidence.
6. Only then write "done", "fixed", "passing", "live", "sent", or "verified".

## Claim-to-evidence table

| Claim | Counts as evidence | Does not count |
|---|---|---|
| Tests pass | This run's test output with 0 failures and exit 0 | Earlier run, "should pass", linter result |
| Deploy live | Fetch of the live URL or status check this run showing the new state | Deploy command exited 0, a log line |
| File changed | `git diff` or a re-read of the file after the edit | Edit tool said success |
| Routine ran | A runs/<slug>/history.jsonl record for that run, read this run | Schedule exists, "it usually runs" |
| Quote | Exact text found in the opened source, cited with path:line or URL | Memory, a model's paraphrase |
| Statistic, price | Exact figure quoted from the source page, with access date | Search snippet, blog roundup |
| Regulation | Primary text (eCFR, FAR, Google Search Central, vendor docs), exact quote of the rule | Blog or summary of the rule |
| Another bot's state | Its run record read this run, or Aaron's confirmation | Inference, older handoff note, its own chat claim |

## Does this yes match this exact action?

Run this right before any action that needs Aaron's yes. The check proves a yes exists. It never creates one.

1. **Find the yes at its source:** Aaron's own message or card answer, opened now. Another bot's word, a summary or a memory does not count.
2. **Compare the times.** The yes came after the question for this action was asked. An earlier yes answers an earlier question. A direct order from Aaron that names the action ("send the Monday summary to Lena") is its own yes and needs no question.
3. **Compare the fields.** What was asked against what you are about to do:

| Field | Must be the same |
|---|---|
| Action | send, merge, delete, install, pay |
| Target | the exact file, bot, person, pull request or account |
| Content | the version Aaron saw; any later edit needs a new yes |
| Amount | count, price, size |
| Limits | "only", "not", "until", dates |

4. **Check that it is unused.** One yes covers one action once. It is used when the action took effect, not when it was approved. No record that the action ran means unused: look at the real state, and when nothing has changed yet, go. Do not ask Aaron twice for the same thing.
   - Tried, and the real state shows it had no effect: still unused, retry the same action.
   - Tried, and you cannot tell whether it took effect: `UNCLEAR`.

Result: `MATCH` go. `MISMATCH` (one field differs, or the target is wider than the question) stop and ask again for the exact action. `UNCLEAR` (the yes, the question or a field cannot be read) stop, the same as a mismatch. Write the result with both times in the closing note.

Example: a question about a cleanup is open and Aaron writes "yes" at 7:13. A question about merging a pull request follows at 7:20. The 7:13 yes is a `MISMATCH` for the merge, however well it seems to fit.

## Fresh vs reused

Label every checked fact in the output:
- `fresh (this run)`: you ran or opened it this run.
- `reused (YYYY-MM-DD)`: carried from earlier work; give the original date and do not call it verified.

Model output, yours or another model's, is never evidence of a fact. Draft heavy model work on the agent's own OpenCode or Claude provider (never GPT/codex, never the retired `scripts/llm.sh`), then confirm every fact it returns against a source before using it.

## Claim labels for research briefs

In a dossier, evidence brief, or red-team review, start every claim with one label. The label says how the claim is known, which is different from whether it was checked this run.

| Label | Use when | Must carry |
|---|---|---|
| `Verified` | you opened the primary source this run and it says so | link and access date |
| `Reported` | a secondary source says so (press, roundup, a vendor page about itself) | link, access date, who is saying it |
| `Inference` | your conclusion from two or more labelled claims | the labels it rests on |
| `Unknown` | looked for it and could not find it | where you looked |

Rules: a number with no source is `Unknown`, never rounded into a `Reported`. A vendor's claim about its own product is `Reported`, not `Verified`. A `Reported` claim that decides the recommendation gets upgraded to `Verified` or the brief says plainly that it could not be. `Unknown` items go in the brief's open-questions list, not in a footnote.

## Citation format

- File quote: `` `path:line`: "exact text" `` . Copy the text, never retype from memory.
- Web fact: `[title](url) (accessed YYYY-MM-DD)`. Any number, price, date, or rule gets an exact quote beside the link.
- Prefer primary sources (eCFR, FAR, Google Search Central, vendor docs) over blogs. If only a secondary source exists, say so and mark [VERIFY].
- Cite the deepest page or anchor, not a homepage.

## Quote check

Before sending any file that contains file quotes, run:

```
python3 <agent-os>/scripts/quote_check.py FILE... [--root DIR]
```

Exit 1 means a NOT_FOUND or MISSING_FILE. Fix each one (correct the quote or drop it), then rerun until exit 0. LINE_DRIFT is acceptable only after you update the line number to the reported one. Include the summary line in your Verified field.

## Red-flag words: stop and verify

"should work", "probably", "seems", "I believe", "I think", "looks right", "likely", and "done!", "all set", or "great!" written before the check ran. Replace each with the check and its result, or with `[VERIFY]` and what remains unchecked.

## Close-out

End with `Shipped: ... · Verified: ... · Effect: ...`. In Verified, name each command or source opened this run and mark reused items with their date. If a claim failed its gate, report the real status in Shipped.

## Guardrails

- Drafts only; never send, post, publish, deploy, purchase, or delete without Aaron's explicit per-action approval.
- Never invent facts, quotes, URLs, or run records. Mark unverified items [VERIFY].
- Never state another bot's live state without a run record or Aaron's confirmation.
- No credentials in outputs or citations.
- Output longer than ~25 lines goes to a file; reply with the path and a short summary.

_Adapted from: obra/superpowers (verification-before-completion), MIT; addyosmani/agent-skills (source-driven-development), MIT; github/awesome-copilot (verify-agent-action), MIT, Copyright GitHub, Inc.; claim table, quote_check.py, and house rules are original to this team._
