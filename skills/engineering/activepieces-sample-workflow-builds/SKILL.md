---
name: activepieces-sample-workflow-builds
description: "Builds a clearly labelled sample Activepieces workflow (forms, approval, log, test recording) without touching live flows, then switches it off and documents removal. Use when asked to create a demo or sample automation in Activepieces for a client-facing or sales showcase."
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-12-26"
---

## Scope and guardrails
1. Create only new items. Every flow, table and form name starts with `SAMPLE`. Never edit or reuse an existing flow, table, or connection, because a shared connection can send real messages.
2. Stop if any test would reach a live flow or connection. Report the blocker instead of continuing.
3. Send no email or message, create no new account, access, or spending, and publish nothing unless the owner gives an explicit yes for that action.
4. Show the label `SAMPLE: made-up company and data. Not client work.` on every form, table, and screen the sample produces, so no recording or screenshot can be mistaken for real work.

## Build procedure
1. Read the job's start notes and plan first, to get limits, approvals, and expected test cases.
2. Use the Activepieces MCP tools in the project. Create the request form, the manager decision form, the status view, and a log table.
3. Keep form field labels plain: letters, numbers and spaces only. Punctuation in labels blocked form submission.
4. For each create-record step, confirm the field mapping is set. A create step with no mapping writes blank rows.
5. Put the Request ID on the receipt, the decision step, and the status page, so each linked flow can be traced to one request.
6. Use made-up names and data only.

## Testing
1. Submit one approval and one rejection through the manager form.
2. Check that the requester's status shows the same answer and comment.
3. Check that the log has one row per request with matching statuses. Delete any blank test rows you created.
4. Log every test result with the request ID.

## Recording
1. Aim for the requested length. Target the full sequence: request submitted with receipt, approval, rejection, status check, and log view.
2. Before the request form is filled in, make sure the request is already submitted and the log row is visible on screen. Zoom out or scroll if the table overflows.
3. Sample each frame at a fixed interval and check for real names, keys, email addresses, and the browser address bar.
4. If sign-in is needed, write click-by-click steps for the owner instead of signing in yourself.

## Shutdown and handover
1. Turn off every sample flow when testing ends. Do not publish.
2. Write a work note with flow IDs, table IDs, test results, file paths, and removal steps.
3. Removal steps: disable the flows, delete the sample flows, then delete the sample table. Do not touch shared connections.
4. Report with three lines: Status, Result, Evidence. Include what was tested, hours and cost used, and any blocker.
5. Log the run as one JSON line. If the history file is read-only, use the shared logging script instead of changing permissions. Give a real token estimate, because a zero may be rejected.

## Done when
- Approval and rejection both pass, the log matches, and the recording is checked frame by frame.
- All sample flows are off, the work note lists removal steps, and nothing outside has received a message.
