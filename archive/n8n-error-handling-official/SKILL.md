---
name: n8n-error-handling-official
description: >-
  Use when building webhook-triggered workflows, scheduled production workflows, wiring per-node error outputs, or any unattended workflow where silent failure would drop user-visible work. Triggers on "webhook", "respond to webhook", "API", "production", "error", "failure", "5xx", "try/catch", "error workflow", "onError", "continueErrorOutput", "error branch", "node error output", "output(1)", "main[1]", "scheduled", or any unattended workflow. Produces error-workflow design proposals, per-workflow errorWorkflow coverage plans, retryOnFail configurations, wired error-output patterns, webhook status-code mapping rules, and heartbeat workflow designs. Never applies changes. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: engineering
  last-reviewed: "2026-11-30"
  adjacent-skills: n8n-public-api, n8n-workflow-lifecycle-official, n8n-debugging-official, n8n-workflow-architect
  review-trigger: Re-evaluate when n8n adds built-in dead-letter queues or changes Error Trigger payload shape.
  origin: n8n-io/skills
  origin-path: skills/n8n-error-handling-official
  origin-sha: 626f50fdf2934116eea2c5469339e03d2d524e83
  license: Apache-2.0
---

## Guardrails
- Default halt-on-error is wrong for unattended webhook, schedule, and queue work; silent failure is the bug this skill prevents.
- Propose a global error workflow with Error Trigger; log workflow id, execution id, timestamp, message; alert on high severity; never swallow.
- Per-workflow setting: settings.errorWorkflow. Applying it is a write that must wait for the owner's explicit yes. Do not tell the agent to PATCH live.
- Per-node: retryOnFail for transient network errors; onError continueErrorOutput must be wired; unwired error outputs are silently lost.
- Webhook/API workflows: error paths return 4xx/5xx, never 200 with an error body.
- Heartbeat: propose a tiny scheduled workflow whose missed cadence is itself a signal; do not create it.
- Inventory of who lacks an error workflow is owned by n8n-public-api / n8n_health.py; this skill designs the fix, that skill detects the gap.
- Never touch WEBHOOK_URL. Never invent endpoints.

## Workflow
1. Identify all unattended workflows: webhook APIs, scheduled jobs, queue workers, agent tools.
2. For each webhook API workflow, confirm every fallible node (HTTP Request, database, third-party API, file operation) has onError: continueErrorOutput and its error output (output(1)) wired to a Respond to Webhook node.
3. Map error cause to status code: caller fault (bad input, auth) → 4xx; system fault (upstream down, timeout, bug) → 5xx. Use structured body { "error": "<short-id>", "message": "<human>" }.
4. Enable retryOnFail on every network-calling node: maxTries 3, waitBetweenTriesMs 1000, retryOnFail true. Absorb transient 429s and blips before error path fires.
5. Design a global error workflow containing an active Error Trigger node. Capture workflow name, execution id, error message, stack trace. Add notification step (Slack, email, on-call). Optionally enqueue retry with backoff.
6. Propose per-workflow settings.errorWorkflow pointing at the published global error workflow. Note: applying requires owner's explicit yes via n8n-public-api write path.
7. Design a heartbeat workflow: Schedule Trigger (e.g., every 5 minutes), no-op Set node, Respond to Webhook (optional). Missed cadence > 2x interval becomes an alert signal. Do not create it.
8. Validate webhook error paths return explicit 4xx/5xx; reject any 200-on-error pattern.
9. Document all proposals in a review artifact for the owner. Stop before any write operation.

## Anti-patterns
- Unwired error outputs: fallible node has continueErrorOutput but output(1) goes nowhere; failure vanishes from logs and caller.
- Single Respond to Webhook for both paths: body shape cannot distinguish success from failure; caller treats error as success.
- 200 on error path: webhook returns 200 with { "error": ... }; HTTP client treats it as success; monitoring cannot separate outages from bad input.
- No workflow-level errorWorkflow: crashes between nodes, timeouts, and unwired-node errors escape all handling.
- Missing retryOnFail on network nodes: transient 429s and blips flood error path and alerts with noise.

## Failure modes
- Error Trigger workflow itself fails: no notification, silent black hole. Mitigate by keeping error workflow minimal and testing it independently.
- Per-workflow errorWorkflow points to unpublished or inactive error workflow: n8n rejects the setting update; coverage gap remains.
- Credentials or pinData leak into error payloads: strip before logging or alerting.
- Heartbeat workflow shares infrastructure with monitored workflows: common-cause failure hides the signal. Run heartbeat on a separate schedule or instance if possible.
- RetryOnFail masks permanent errors (e.g., 401, 403): configure retryable status codes or filter in node options.

## Composability
- n8n-public-api: detects workflows missing errorWorkflow, fetches execution history for 7-day error counts, enumerates scheduled workflows for heartbeat gap analysis.
- n8n-workflow-lifecycle-official: manages publish/activate state of the proposed error workflow and heartbeat workflow.
- n8n-debugging-official: inspects failed executions (GET /api/v1/executions/{id}?includeData=true) to classify error causes for status-code mapping.
- n8n-workflow-architect: incorporates error-handling patterns into new workflow designs from the start.

_Adapted from: n8n-io/skills (skills/n8n-error-handling-official) and Code Cheese n8n fit constraints._
