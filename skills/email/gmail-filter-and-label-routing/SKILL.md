---
name: gmail-filter-and-label-routing
description: "Builds, renames, or repairs Gmail labels and filters that route notification mail into sub-folders while keeping must-see mail visible in the Inbox. Use when setting up or auditing label and filter routing across one or more Gmail inboxes."
metadata:
  version: "1.0.0"
  domain-category: email
  last-reviewed: "2026-12-26"
---

# Gmail filter and label routing

## Procedure

1. **Confirm approval before any live change.** Get the owner's explicit yes for label and filter changes in each inbox. Do not mark mail read, archive, delete, send, or unsubscribe unless that step is separately approved. Why: live rules change what the owner sees, and an unapproved change is hard to notice.

2. **Snapshot current state.** Record every filter (criteria and actions) and every label for each inbox in the run folder. Store no message bodies, sign-in codes, tokens, or addresses of other people. Write the undo steps next to the snapshot. Why: the snapshot is the only reliable way to restore routing if a filter misfires.

3. **Inventory existing labels before creating anything.** Look for an existing label that already holds the mail, often nested under a parent such as Automation. Why: a new label duplicates mail and leaves the old folder in use.

4. **Rename first, then verify.** Rename the existing label to the intended name and location, such as a top-level folder. Then create only the missing parts. Check that the old mail and the attached filters still show under the new name. Why: renaming keeps the old messages and filters attached, so creating a new folder first splits the history.

5. **Create the sub-folder structure.** Use one parent label with a small set of children, each named for the action it drives. Create the same structure in every inbox that needs it. Why: a consistent layout across inboxes makes the same search work everywhere.

6. **Classify the mail kinds before writing any filter.** Use three tiers:
   - Must-see (security, access tokens, app or sign-in notices, password or 2-step changes, billing, exposed secrets, mail from a real person): stays in the Inbox and stays unread.
   - Routine (CI failures, bot updates, digests): labelled and skipped from the Inbox.
   - Fallback (any sender-matched mail that fits no kind): labelled only, stays in the Inbox.
   Why: a fixed tier list stops a new notification type from silently disappearing.

7. **Exclude must-see kinds inside every skip-Inbox search.** Add the must-see terms as exclusions in each routine filter's own query. Do not rely on filter order. Why: Gmail applies every matching filter, so one skip-Inbox filter overrides the others regardless of where it sits.

8. **Replace overlapping filters; do not stack.** Delete or edit older filters that cover the same senders. Remove any old filter that marks mail read or hides security notices. Why: old filters keep matching and override the new routing.

9. **Apply to existing mail.** Run each filter against existing matching mail (the Gmail option to apply to matching conversations, or a search followed by apply label). Return a must-see message to the Inbox only when it is recent and has not been handled. Why: applying without this step leaves history in the wrong place, and an old must-see item should not be buried.

10. **Test each kind against real past mail.** For each kind, run the filter's exact query on real messages. Confirm every match appears under exactly one sub-folder, that no must-see message is hidden, and that unread state is unchanged. Why: a filter can look right on paper and still overlap or hide mail.

11. **Read back the final state.** List all filters and labels in each inbox and compare with the snapshot. Confirm the changes match the plan and nothing else moved. Why: a read-back catches an unintended edit that a test search would not reveal.

12. **Version the rules.** If the rules are stored in a repository, commit them to a branch and open a pull request without merging it. Note any conflict with an open pull request. Why: a later sync from the old rule file can silently undo the change.

13. **Report.** Give before and after counts per inbox and sub-folder, the test results, the read-back list, the undo steps, the pull request link, and anything not done or not checkable.

## Pitfalls to avoid

- Creating a new label instead of renaming: duplicates mail and splits history.
- Relying on filter order: Gmail applies all matches, so a skip-Inbox filter wins.
- Leaving old filters in place: they keep matching and can hide security mail.
- Testing only sender match: the search must match the real query and the must-see exclusions.
- Merging the rule change or deleting mail without approval: keeps the change reviewable and reversible.
- Writing codes, tokens, sign-in links, or full addresses into shared notes: these are sensitive, so use counts and generic descriptions instead.

## How the result should look

- Must-see mail is visible in the Inbox and unread.
- Each routine message is under exactly one sub-folder.
- Filters and labels match the plan, with no leftover duplicate rules.
- The report includes counts, test results, undo steps, and open items.

## How to check

- Run each kind's query and confirm one sub-folder per message.
- Confirm zero must-see messages are skipped from the Inbox.
- Compare the final filter list against the snapshot and list every difference.
