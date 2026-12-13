---
name: n8n-operations
description: >-
  Use for any self-hosted n8n work through the public REST API: read-only
  inventory and health snapshots (silent failures, missed schedules, execution
  forensics), designing error handling for unattended workflows (error
  workflow, retryOnFail, wired error outputs, webhook status codes, heartbeat),
  and the propose-only workflow lifecycle (plan, build, validate, test,
  organize, handoff). Triggers: n8n, workflow, webhook, "respond to webhook",
  production, error workflow, onError, continueErrorOutput, scheduled,
  execution, publish, deploy, folder. Drafts only; every write needs the
  owner's explicit yes.
metadata:
  version: "2.0.0"
  domain-category: engineering
  last-reviewed: "2026-12-13"
  adjacent-skills: markdown-native-agent-files
  review-trigger: "Re-check when the n8n API version, the Error Trigger payload shape, or the wrapper allowlist changes, or when n8n adds built-in dead-letter queues."
  origin: "merge of n8n-error-handling-official, n8n-public-api, n8n-workflow-lifecycle-official (n8n-io/skills, Apache-2.0)"
  origin-path: skills/n8n-error-handling-official; skills/n8n-extending-mcp-official; skills/n8n-workflow-lifecycle-official
  origin-sha: 626f50fdf2934116eea2c5469339e03d2d524e83
  license: Apache-2.0
---

# n8n Operations

One skill for running, fixing, and proposing n8n workflows. It has three modes; pick by the job, then read the matching reference.

| Mode | Use when | Read |
| --- | --- | --- |
| INSPECT | You need inventory, a health snapshot, missed schedules, silent-failure detection, or execution forensics | `references/public-api.md` |
| HARDEN | An unattended workflow (webhook, schedule, queue, agent tool) must not fail silently | `references/error-handling.md` |
| LIFECYCLE | You are creating, changing, organizing, naming, testing, or handing off a workflow | `references/workflow-lifecycle.md` |

A full pass over a production workflow uses all three in order: INSPECT to find the gaps, LIFECYCLE to draft the change, HARDEN to make it fail loudly.

## Guardrails (all modes)

- **Drafts only.** Every write (create, edit, activate, run, delete, a `settings.errorWorkflow` change) is a drafted request that stops for the owner's explicit yes. Never tell the agent to PATCH or POST live.
- **REST only, GET only.** No MCP tools exist in this environment. Never name `update_workflow`, `validate_workflow`, `test_workflow`, `publish_workflow`, or `create_workflow_from_code` as actions. The read-only wrapper allows `/api/v1/workflows`, `/api/v1/workflows/{id}`, `/api/v1/executions`, `/api/v1/executions/{id}`. Nothing else, and no env, settings, or credential endpoints.
- **Use the bundled script.** Run `scripts/n8n_health.py` (inventory, missed-schedules, forensics, snapshot, sanitize) instead of reimplementing it. Live mode reads `N8N_BASE_URL` and `N8N_API_KEY` and refuses if either is missing; fixture mode is for tests.
- **Confirm before calling.** Check paths and query parameters in https://docs.n8n.io/api/api-reference/ immediately before a live call.
- **No secrets.** Never hardcode a host, IP, or port. Never touch `WEBHOOK_URL`. Never print `N8N_API_KEY` or the env file. Strip `pinData` and credentials from every payload before it reaches a model, a log, or a snapshot.
- **No silent failure.** An error output that goes nowhere, a webhook that answers 200 with an error body, or an unattended workflow with no error workflow are the bugs this skill exists to prevent.
- **Invent nothing.** Placeholder credential references only (`{{ $credentials.myPostgres }}`). Do not invent endpoints, parameters, or connection rules.

## Procedure

1. **Classify the request** as INSPECT, HARDEN, or LIFECYCLE and read that reference in full.
2. **INSPECT first when the request touches existing workflows.** Search the inventory by name, tag, or folder so no proposal duplicates a flow that already exists.
3. **Do the mode's workflow** from its reference. Run the bundled script for anything it covers.
4. **Sanitize** any execution or workflow JSON through the `sanitize` subcommand before analyzing it. If it is still too large, summarize node by node instead of passing the whole file.
5. **Validate the draft** with the LIFECYCLE checklist, including its error-output rule: an error output is wired only when the source node has `onError: 'continueErrorOutput'`.
6. **Package and stop.** Hand over the proposal (draft JSON or change list, validation checklist, test plan, organize notes, error-handling design) and wait for the owner's yes before any write.

## Anti-patterns

- Raw `curl` with `N8N_API_KEY` outside the wrapper, or retrying a refused path another way.
- Naming an MCP tool as a callable action.
- Unwired error outputs: a fallible node has `continueErrorOutput` but `output(1)` goes nowhere, so the failure vanishes.
- A single Respond to Webhook node for success and failure, so the caller cannot tell them apart.
- `200` on an error path. Error paths return 4xx for caller fault (bad input, auth) and 5xx for system fault (upstream down, timeout, bug).
- Returning execution JSON to a model with `pinData` or credentials still in it.
- Proposing a new workflow without searching the inventory first.

## Failure modes

- **The Error Trigger workflow itself fails:** nothing is notified. Keep the error workflow minimal and test it on its own.
- **A per-workflow `errorWorkflow` points at an unpublished or inactive workflow:** n8n rejects the setting and the gap stays open.
- **`retryOnFail` masks permanent errors (401, 403):** restrict retryable status codes or filter in node options.
- **The heartbeat shares infrastructure with what it watches:** a common-cause failure hides the signal. Run it separately where possible.
- **A sanitized payload is still too large for the context:** summarize node by node.
- **A test plan misses a side-effecting node** (Code, unpinned HTTP Request, file writes, child workflows, waits): the operator runs it and triggers real actions. List those nodes explicitly.
- **The wrapper or API changes:** a path is refused or the validation rules drift. Re-confirm against the official reference and stop rather than work around it.

## Composability

- `failure-recovery`: the shared retry, escalate, fallback, and rollback procedure when a call itself fails.
- The owner of this instance approves every write. This skill never applies one.

## Mode references

- `references/public-api.md`: INSPECT. Read-only inventory, health snapshot, forensics, the bundled script.
- `references/error-handling.md`: HARDEN. Error workflow, per-node retries, status-code mapping, heartbeat.
- `references/workflow-lifecycle.md`: LIFECYCLE. Plan, build, validate, test, organize, handoff.

_Adapted from n8n-io/skills (n8n-error-handling-official, n8n-extending-mcp-official, n8n-workflow-lifecycle-official) at 626f50fdf2934116eea2c5469339e03d2d524e83, Apache-2.0. Merged into one skill in Dec 2026; the three original skills are kept in the repo archive._
