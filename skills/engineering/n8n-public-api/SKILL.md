---
name: n8n-public-api
description: >-
  Use when the operator needs read-only inventory, silent-failure detection, execution forensics, or a Watchdog health
  snapshot from a self-hosted n8n instance via the public REST API. Triggers: health inventory, missed schedules,
  silent failures, execution forensics, watchdog snapshot. Produces sanitized workflow lists, missed-schedule flags,
  stripped execution payloads, and a redacted Watchdog JSON. All writes are propose-only. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: "engineering"
  last-reviewed: "2026-11-30"
  adjacent-skills: "n8n-error-handling-official, n8n-workflow-lifecycle-official, n8n-debugging-official, n8n-workflow-architect"
  review-trigger: "Review when n8n API version changes or wrapper allowlist expands."
  origin: "n8n-io/skills (REST facts from n8n-extending-mcp-official) plus official API reference as source of truth"
  origin-path: "skills/n8n-extending-mcp-official"
  origin-sha: "626f50fdf2934116eea2c5469339e03d2d524e83"
  license: "Apache-2.0"
---
## Guardrails
- No MCP tools exist in this environment. Never name MCP tools as actions (no update_workflow, validate_workflow,
  get_workflow_execution, publish_workflow, etc.). REST only.
- GET-only wrapper; allowlist /api/v1/workflows, /workflows/{id}, /executions, /executions/{id}. No POST/PUT/PATCH/DELETE.
  No env, settings, or credential endpoints. Never touch WEBHOOK_URL.
- Never hardcode host, IP, or port. Never print N8N_API_KEY or the env file.
- Strip pinData and credentials from payloads before any LLM call or snapshot.
- Confirm paths and query params in https://docs.n8n.io/api/api-reference/ immediately before a call. You MAY mention
  these well-known patterns only as things to confirm: GET /api/v1/workflows, GET /api/v1/workflows/{id},
  GET /api/v1/executions, GET /api/v1/executions/{id} with includeData for forensics.
- A bundled stdlib script lives at scripts/n8n_health.py (inventory, missed-schedules, sanitize, snapshot, forensics).
  Tell the agent to run the script rather than reimplement it. Live mode uses N8N_BASE_URL and N8N_API_KEY; fixture
  mode is for tests.
- Workflow writes, activates, runs, deletes: draft the request and stop for the owner's yes.

## Workflow
1. Read N8N_BASE_URL and N8N_API_KEY from environment; refuse if missing in live mode.
2. Confirm endpoint paths and query parameters against https://docs.n8n.io/api/api-reference/.
3. Run scripts/n8n_health.py with the desired subcommand (inventory, missed-schedules, forensics, snapshot, sanitize).
4. For forensics: call GET /api/v1/executions/{id}?includeData=true via the wrapper, then pipe JSON through the
   sanitize subcommand before any LLM consumption.
5. For health snapshot: run the snapshot subcommand; it emits JSON with ts, api_reachable, workflow counts, workflows
   missing error handlers, errors_7days, schedules_overdue, waiting count, pruning caveats, alerts. Redact instance
   location and secrets.
6. For any write intent (create, edit, activate, run, delete): draft the exact request body and headers, present to
   the owner, and stop until explicit yes.

## Anti-patterns
- Raw curl with N8N_API_KEY outside the wrapper.
- Inventing endpoints or query parameters not listed in the official reference.
- Returning execution JSON to an LLM without stripping pinData and credentials.
- Applying workflow changes without the owner's explicit yes.
- Hardcoding host, port, or webhook URLs in scripts or prompts.

## Failure modes
- Wrapper rejects a request because the method or path is not allowlisted; agent must not retry with raw curl.
- Official reference changes a path or parameter; agent must re-confirm before the next call.
- Execution payload exceeds context window after sanitization; agent must summarize node-by-node instead of passing full JSON.
- Missing N8N_BASE_URL or N8N_API_KEY in live mode; script exits with actionable error message.

## Composability
- n8n-error-handling-official: uses this skill's inventory to find workflows missing errorWorkflow settings; proposes
  Error Trigger designs for approval.
- n8n-workflow-lifecycle-official: consumes sanitized execution data from this skill for promotion gates; never calls
  MCP validate_workflow.
- n8n-debugging-official: that skill assumes MCP; this skill provides the REST forensics path (GET /executions/{id}
  ?includeData=true via wrapper + sanitize) and should be used instead for self-hosted operators.
- n8n-workflow-architect: reads inventory and missed-schedule flags to recommend architectural changes; writes stay
  propose-only.

_Adapted from: n8n-io/skills (n8n-extending-mcp-official) and https://docs.n8n.io/api/api-reference/_
