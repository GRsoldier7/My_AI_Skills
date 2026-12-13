# INSPECT: read-only inventory and health through the public REST API

Use for a health inventory, missed schedules, silent failures, execution forensics, or a Watchdog snapshot from a self-hosted n8n instance.

## Rules

- GET-only wrapper. Allowlist: `/api/v1/workflows`, `/workflows/{id}`, `/executions`, `/executions/{id}`. No POST, PUT, PATCH, or DELETE. No env, settings, or credential endpoints. Never touch `WEBHOOK_URL`.
- Never hardcode host, IP, or port. Never print `N8N_API_KEY` or the env file.
- Strip `pinData` and credentials from payloads before any model call or snapshot.
- Confirm paths and query parameters in https://docs.n8n.io/api/api-reference/ right before a call. Well-known patterns, to be confirmed rather than assumed: `GET /api/v1/workflows`, `GET /api/v1/workflows/{id}`, `GET /api/v1/executions`, `GET /api/v1/executions/{id}` with `includeData` for forensics.
- Run `scripts/n8n_health.py` instead of reimplementing it. Subcommands: `inventory`, `missed-schedules`, `forensics`, `snapshot`, `sanitize`. Live mode needs `N8N_BASE_URL` and `N8N_API_KEY`; fixture mode is for tests.

## Workflow

1. Check that `N8N_BASE_URL` and `N8N_API_KEY` are set. Refuse live mode if either is missing.
2. Confirm the endpoint paths and query parameters against the official reference.
3. Run `scripts/n8n_health.py` with the subcommand for the job.
4. Forensics: fetch `GET /api/v1/executions/{id}?includeData=true` through the wrapper, then pipe the JSON through `sanitize` before reading it.
5. Health snapshot: `snapshot` emits JSON with `ts`, `api_reachable`, workflow counts, workflows missing error handlers, `errors_7days`, overdue schedules, waiting count, pruning caveats, and alerts. Redact the instance location and any secrets.
6. Write intent (create, edit, activate, run, delete): draft the exact request body and headers, show them to the owner, and stop.

## Anti-patterns

- Raw `curl` with `N8N_API_KEY` outside the wrapper.
- Invented endpoints or query parameters.
- Execution JSON passed to a model with `pinData` or credentials in it.
- Applying a workflow change without the owner's explicit yes.

## Failure modes

- The wrapper refuses a method or path that is not allowlisted. Do not retry with raw `curl`.
- The official reference changes a path or parameter. Re-confirm before the next call.
- The sanitized payload is still too large for the context. Summarize node by node.
- A missing variable in live mode. The script exits with an actionable message; report it.
