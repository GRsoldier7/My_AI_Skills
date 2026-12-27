---
name: sam-gov-notice-lookup-and-pull
description: "Pulls federal contract notices from the SAM.gov API under a strict daily request cap, filters and dedupes them locally, and verifies a single notice's deadline, set-aside and attachments at the source before anything reaches a brief. Use for any SAM.gov notice pull, lookup or deadline check."
metadata:
  version: "1.0.0"
  domain-category: govcon
  last-reviewed: "2026-12-26"
---

# SAM.gov notice pull and lookup

## Procedure

1. **Load context first.** Read the work folder's state file (last good pull date), `seen.jsonl`, the pipeline file, and the value gate and NAICS list in the profile. Check which tools and packages exist before relying on them.

2. **Get the API key without exposing it.** Read it from the vault path inside the script. Never print it, write it to a log or file, or echo any URL containing it. Use `-I` when running Python on downloaded data.

3. **Set a hard request cap before the first call.** Use at most 8 requests per run until the real daily limit is confirmed. Count every attempt, including failed ones. Why: a failed request still spends quota.

4. **Pull the whole window unfiltered, in pages of 1000.** `postedFrom` and `postedTo` are both required, in MM/dd/yyyy. The window runs from the last good pull date to today. On the first run, use the last 7 days. Why: server-side filters cost the same quota, so filter on this machine.

5. **Verify paging on page 2.** Confirm its notice IDs differ from page 1 and the reported total is consistent. Why: offset meaning can differ from what the docs suggest, and overlapping pages silently double-count.

6. **Handle network errors with backoff.** Retry transient failures, but each retry uses the cap. If the window needs more than the cap allows, pull per NAICS code instead of guessing.

7. **Filter locally, then dedupe.** Keep a notice if NAICS, set-aside code or a title keyword matches the profile's lists. Drop any notice ID already in `seen.jsonl`, then append the new IDs with their date. Why: dedupe must run before counting, or the same notice shows up as new every day.

8. **Save and update state only after success.** Write kept notices to `raw/<date>.json`. Update the state file only after a complete pull and a successful dedupe. Why: a partial pull that updates state causes the next run to skip notices.

9. **Check one notice at the source.** Fetch the public opportunity record and its attachment list. Download attachments into a new empty directory, and pass paths as arguments. Read the full description before scoring. Why: search-result summaries can be stale or truncated.

10. **Use the fallback when pages are blocked.** If the public opportunity page refuses anonymous fetch, query the public search endpoint with an exact match on the solicitation number. Why: it returns the same record when the page endpoint blocks access.

11. **Read documents with the tools you have.** Spreadsheets (.xlsx) can be read by unzipping and parsing the shared-strings and sheet XML with `python3 -I`. Do not assume PDF tools are installed. Check first. If none is available, list the file under 'Needs human check'. Why: missing PDF tools otherwise fail silently mid-run.

12. **Do not disable TLS verification.** If a certificate error blocks a source, record that source as unchecked. Why: a source you could not verify cannot support a deadline.

13. **Re-check before any deadline or set-aside reaches a brief.** Confirm the response date and time zone, scope, set-aside and notice status against the source. Report any difference from the earlier read. Why: deadlines move, sometimes earlier, and the notice text can disagree with the system date.

14. **Score, then write.** Write a one-page lead draft only for notices at or above the value gate. Count the rest without listing them.

15. **Log and reply.** Append one history line with the effect of the run. Reply with the file paths.

## Output

- **First line:** data source status. State whether the key worked, the requests used against the cap, notices pulled, matches and new matches.
- **Each lead:** notice ID, title, agency and office, NAICS, set-aside, notice type, posted date, deadline with time zone, source link, fit, gaps, and the next step with its date.
- **Needs human check:** every notice or document you could not open, with the reason.
- **Unverified leads:** if the key failed and you used the open web, mark every lead 'unverified, web-only'.

## Verification before reporting

- Counts reconcile: pulled equals kept plus dropped, and new equals kept minus already-seen.
- Grep every output file for the key string. Finish only if none is found.
- Every deadline in the brief has a source check and a time zone.

## Limits

- Draft only. Do not submit, register, edit the SAM record, or contact an agency or partner.
- Do not state any registration or certification status that the public record does not confirm.
