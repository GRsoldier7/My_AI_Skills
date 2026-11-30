---
name: n8n-workflow-lifecycle-official
description: >-
  Use when proposing an end-to-end n8n workflow lifecycle (plan, build, validate, test, organize, handoff) using only
  GET /api/v1/workflows and /api/v1/workflows/{id} via the read-only wrapper. Triggers on create, design, lay out,
  organize, structure, sticky, describe, ship, deploy, publish, name, or folder/project requests. Produces a
  propose-only packet containing a draft workflow JSON or change list, a validation checklist, a test plan, and an
  organize proposal (names, folders, descriptions). Stops before any write; the operator must approve. Drafts only.
metadata:
  version: "1.0.0"
  domain-category: "engineering"
  last-reviewed: "2026-11-30"
  adjacent-skills: "n8n-workflow-architect,n8n-public-api,n8n-error-handling-official,n8n-debugging-official"
  review-trigger: "Any n8n version upgrade or wrapper allowlist change invalidates REST paths or validation rules."
  origin: "n8n-io/skills"
  origin-path: "skills/n8n-workflow-lifecycle-official"
  origin-sha: "626f50fdf2934116eea2c5469339e03d2d524e83"
  license: "Apache-2.0"
---
## Guardrails
- Read only: GET /api/v1/workflows and /api/v1/workflows/{id} via the wrapper. No POST, PATCH, PUT, DELETE.
- Never call MCP tools (create_workflow_from_code, update_workflow, validate_workflow, test_workflow, publish_workflow, get_workflow_details).
- Never touch WEBHOOK_URL, never hardcode hosts, never print credentials or pinData.
- Every write action (create, edit, activate, run, delete) requires Aaron's explicit yes. This skill drafts; it does not apply.
- Strip credentials and pinData from any workflow or execution JSON before returning to an LLM or log.
- Confirm method, path, and query parameters in https://docs.n8n.io/api/api-reference/ before calling.
- Cross-reference n8n-workflow-architect for design principles; do not restate them.
- Cross-reference n8n-error-handling-official for error-workflow design; do not duplicate.
- Cross-reference n8n-debugging-official for execution forensics; do not duplicate.
- If the wrapper or instance blocks folders, tell the operator explicitly and propose a path.

## Workflow
1. **PLAN**: GET /api/v1/workflows to inventory existing flows. Search by name, tag, or folder to avoid duplicates. Note folder structure if folders are enabled. Record findings in the proposal.
2. **BUILD**: Draft workflow JSON or a structured change list (add/remove nodes, rewire connections, update parameters). Use placeholder credential references (e.g., `{{ $credentials.myPostgres }}`). Do not call any create or update endpoint.
3. **VALIDATE**: Run a manual checklist on the draft:
   - All required node parameters present and typed correctly.
   - Connections object: every `.add()` target appears in `connections`; no `.to()`-inside-`.add()` traps.
   - Fan-outs expanded to separate connection entries; merge indexes match branch count.
   - Error outputs wired only with `onError: 'continueErrorOutput'` on the source node.
   - Credentials left as placeholders; operator must create or map real ones.
   - Workflow description captures what and why (1-2 sentences).
4. **TEST**: Write a test plan for the operator:
   - Identify trigger type; describe mock payload or `prepare_workflow_pin_data` equivalents.
   - List nodes that can change outside state (Code, HTTP Request without a pin, file writes, child-workflow calls, command runners, waits, tables) and warn the operator.
   - Define success criteria: expected output shape, status codes, side-effect assertions.
   - Do not run or activate the workflow.
5. **ORGANIZE**: Propose naming and structure:
   - Workflow name: verb-first, scoped (e.g., `Send weekly customer report`).
   - Node names: describe action in this flow (e.g., `Fetch active customers`).
   - Sub-workflow tags: `subworkflow`, domain tag, `tool` for discovery.
   - Folder: propose existing folder ID or new folder name; if folders unavailable, note UI limitation.
   - Node groups: if >7 boxes with groups collapsed, propose 3-5 connected, trigger-free groups (e.g., `Validate input`, `Enrich order`, `Notify`).
6. **HANDOFF**: Package the proposal (draft JSON, validation checklist, test plan, organize notes) and stop. Await operator yes before any write.

## Anti-patterns
- **Silent duplicate**: Proposing a new workflow without searching existing inventory first.
- **MCP assumption**: Referencing `validate_workflow`, `test_workflow`, or `publish_workflow` as callable tools.
- **Credential leak**: Including real credential values or `pinData` in the draft or logs.
- **Webhook mutation**: Proposing any change to `WEBHOOK_URL` or hardcoding instance hostnames.
- **Auto-apply**: Instructing the operator to run a write endpoint without explicit approval.

## Failure modes
- Wrapper allowlist shrinks: `/api/v1/workflows` or `/api/v1/workflows/{id}` removed; PLAN and BUILD lose inventory source.
- Instance unregistered: folder tools absent; ORGANIZE cannot place workflows, must surface limitation.
- Version drift: n8n API changes connection schema or validation rules; VALIDATE checklist becomes stale.
- Side-effect surprise: TEST plan misses a non-pinned node; operator executes and triggers real actions.
- Credential placeholder mismatch: Operator maps wrong credential type; workflow fails at runtime.

## Composability
- **n8n-workflow-architect**: Provides design patterns, node-config rules, and expression guidance. Reference for BUILD decisions.
- **n8n-public-api**: Supplies the GET-only wrapper and inventory scripts. Use its `/api/v1/workflows` and `/api/v1/workflows/{id}` calls for PLAN.
- **n8n-error-handling-official**: Defines error-workflow wiring, retryOnFail, and Error Trigger patterns. Reference for VALIDATE error-output checks.
- **n8n-debugging-official**: Covers execution forensics via `/api/v1/executions/{id}`. Reference for TEST plan failure analysis.

_Adapted from: n8n-io/skills (skills/n8n-workflow-lifecycle-official) and Code Cheese n8n fit constraints._
