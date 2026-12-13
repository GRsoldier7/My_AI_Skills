# HARDEN: error handling for unattended workflows

Applies to webhook-triggered, scheduled, queue, and agent-tool workflows, anywhere silent failure would drop user-visible work.

## Rules

- Default halt-on-error is wrong for unattended work.
- Propose a global error workflow with an Error Trigger. Log workflow id, execution id, timestamp, and message. Alert on high severity. Never swallow.
- Per-workflow setting: `settings.errorWorkflow`. Applying it is a write that waits for the owner's yes.
- Per node: `retryOnFail` for transient network errors. `onError: continueErrorOutput` must be wired; an unwired error output is silently lost.
- Webhook and API workflows return 4xx or 5xx on error, never 200 with an error body.
- Heartbeat: propose a small scheduled workflow whose missed cadence is itself a signal. Do not create it.

## Workflow

1. List every unattended workflow: webhook APIs, scheduled jobs, queue workers, agent tools.
2. For each webhook API workflow, confirm every fallible node (HTTP Request, database, third-party API, file operation) has `onError: continueErrorOutput` and that its error output (`output(1)`) is wired to a Respond to Webhook node.
3. Map the cause to a status code: caller fault (bad input, auth) to 4xx; system fault (upstream down, timeout, bug) to 5xx. Use a structured body: `{ "error": "<short-id>", "message": "<human>" }`.
4. Enable `retryOnFail` on every network-calling node: `maxTries` 3, `waitBetweenTriesMs` 1000, `retryOnFail` true. Transient 429s and blips get absorbed before the error path fires.
5. Design the global error workflow with an active Error Trigger node. Capture workflow name, execution id, error message, and stack trace. Add a notification step (Slack, email, on-call). Optionally enqueue a retry with backoff.
6. Propose `settings.errorWorkflow` per workflow, pointing at the published global error workflow. Applying it requires the owner's explicit yes.
7. Design a heartbeat workflow: Schedule Trigger (for example every 5 minutes), a no-op Set node, an optional Respond to Webhook. A missed cadence beyond 2x the interval becomes an alert.
8. Confirm webhook error paths return an explicit 4xx or 5xx. Reject any 200-on-error pattern.
9. Write every proposal into a review artifact for the owner. Stop before any write.

## Finding the gaps

Run the INSPECT mode first: `scripts/n8n_health.py inventory` lists workflows and flags those missing an error handler, `missed-schedules` enumerates scheduled workflows for heartbeat gap analysis, and the snapshot reports 7-day error counts. INSPECT detects the gap; this mode designs the fix.

## Anti-patterns

- Unwired error outputs.
- One Respond to Webhook node for both paths.
- 200 on the error path, so clients and monitoring treat failure as success.
- No workflow-level `errorWorkflow`: crashes between nodes, timeouts, and unwired-node errors escape all handling.
- No `retryOnFail` on network nodes: transient blips flood the alerts.

## Failure modes

- The Error Trigger workflow fails and becomes a silent black hole.
- `errorWorkflow` points at an unpublished or inactive workflow.
- Credentials or `pinData` leak into error payloads. Strip them before logging or alerting.
- The heartbeat shares infrastructure with the monitored workflows.
- `retryOnFail` masks permanent errors (401, 403).
