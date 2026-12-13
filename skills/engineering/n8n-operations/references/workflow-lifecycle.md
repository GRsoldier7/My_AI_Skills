# LIFECYCLE: plan, build, validate, test, organize, handoff

Use when proposing a new n8n workflow or a change to one. Reads use only `GET /api/v1/workflows` and `GET /api/v1/workflows/{id}`. The output is a propose-only packet. Stops before any write.

## Rules

- Never call MCP tools (`create_workflow_from_code`, `update_workflow`, `validate_workflow`, `test_workflow`, `publish_workflow`, `get_workflow_details`).
- Every write action (create, edit, activate, run, delete) requires the owner's explicit yes. This mode drafts; it does not apply.
- If the instance or wrapper blocks folders, say so and propose a path.

## 1. PLAN

Fetch `/api/v1/workflows` and search by name, tag, or folder to avoid duplicates. Note the folder structure if folders are enabled. Record the findings in the proposal.

## 2. BUILD

Draft the workflow JSON or a structured change list (add or remove nodes, rewire connections, update parameters). Use placeholder credential references such as `{{ $credentials.myPostgres }}`. Call no create or update endpoint.

## 3. VALIDATE

Run this checklist on the draft:

- All required node parameters are present and typed correctly.
- Connections: every `.add()` target appears in `connections`; no `.to()` inside `.add()`.
- Fan-outs are expanded to separate connection entries; merge indexes match the branch count.
- Error outputs are wired only with `onError: 'continueErrorOutput'` on the source node.
- Credentials are placeholders; the operator creates or maps the real ones.
- The workflow description says what it does and why, in one or two sentences.

## 4. TEST

Write a test plan for the operator:

- Name the trigger type and describe the mock payload or the `prepare_workflow_pin_data` equivalent.
- List the nodes that can change outside state (Code, HTTP Request without a pin, file writes, child-workflow calls, command runners, waits, tables) and warn about them.
- Define success: expected output shape, status codes, side-effect assertions.
- Do not run or activate the workflow.

## 5. ORGANIZE

- Workflow name: verb-first and scoped, for example `Send weekly customer report`.
- Node names: describe the action in this flow, for example `Fetch active customers`.
- Sub-workflow tags: `subworkflow`, a domain tag, and `tool` for discovery.
- Folder: propose an existing folder ID or a new folder name; note the UI limitation if folders are unavailable.
- Node groups: with more than 7 boxes, propose 3 to 5 connected, trigger-free groups such as `Validate input`, `Enrich order`, `Notify`.

## 6. HANDOFF

Package the proposal (draft JSON, validation checklist, test plan, organize notes) and stop. Wait for the owner's yes before any write.

## Anti-patterns

- A silent duplicate: proposing a workflow without searching the inventory first.
- An MCP assumption: treating a validate, test, or publish tool as callable.
- A credential leak: real credential values or `pinData` in the draft or logs.
- Webhook mutation: any proposed change to `WEBHOOK_URL`, or a hardcoded hostname.
- Auto-apply: telling the operator to run a write endpoint without approval.

## Failure modes

- The allowlist shrinks and PLAN and BUILD lose their inventory source.
- Folders are unavailable on the instance, so ORGANIZE cannot place the workflow.
- Version drift makes the VALIDATE checklist stale.
- The TEST plan misses a non-pinned node and the operator triggers real actions.
- The operator maps the wrong credential type and the workflow fails at runtime.
