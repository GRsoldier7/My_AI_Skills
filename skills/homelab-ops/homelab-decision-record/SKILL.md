---
name: homelab-decision-record
description: "Use when a home-lab change sets a CPU quota, memory limit, alert threshold, repeat interval, schedule, routing rule, credential path or access path, when deciding where a new service should live (LXC container, VM, Docker, host) or how to split, move, expose or back it up, and, where homelab-access-diagnosis is not installed, when diagnosing a fault on a Proxmox host, LXC, VM, Prometheus, Alertmanager, Telegram alerts, backups or SSH keys. Searches earlier decisions first, checks the design before anything is built, enforces root cause before fix, and records the reason as an ADR (a one-page decision note)."
metadata:
  version: "1.1.0"
  domain-category: homelab
  last-reviewed: "2026-12-16"
---
# Home-Lab Decision Record

## 1. Search first
Before proposing any change, search existing ADRs for that host or service (`grep -ril <service> <adr-dir>`). Read matches. If an accepted ADR covers it, cite it; do not re-diagnose or silently contradict it.

Then pick the path: something is broken, go to 2. Something new, moved or redesigned, go to 3. Only a setting changes and nothing is broken, go to 4. A setting that should cure a fault ("it is slow, raise the quota") goes through 2 first.

## 2. Root-cause gate (no fix without evidence)
All diagnosis is read-only: status, logs, config reads, metrics queries. If the homelab-access-diagnosis skill is installed, use it to reach the machine and collect facts.
1. Observe or reproduce. Record the exact trigger and time (CT).
2. Read the actual error or log line in full; note file:line.
3. Check recent changes: config diffs, package updates, ADRs, history lines.
4. State ONE hypothesis: "X is the cause because Y."
5. Test it with the smallest read-only check. Wrong: form a new hypothesis; do not stack guesses.
6. Evidence names the cause? Only then propose a fix.

## 3. Design gate (new, moved or redesigned)
1. Answer the questions in [references/design-check.md](references/design-check.md) from facts: measured use, real data size, who needs access. Write "unknown" where you do not know; do not fill it in.
2. Give two real options, and "leave it as it is" as the third.
3. Stop when one of these has no answer: where the data lives, how it is restored, who can reach it. Those three are the ones that hurt later.
4. Recommend one, in one sentence, with what would change your mind. The owner decides. Then write the ADR (section 5) before building.

## 4. Propose, then change
- Every state change (edit, restart, key change, quota, rule) is a proposal with exact command, backup/snapshot step, and undo. Run it only after the owner approves that specific change.
- One change at a time. Verify after each: rerun the failing check, confirm metrics and logs.
- After 3 failed fixes, stop. Report what each fix showed and question the design (shared state, coupling, wrong layer) with the owner before attempt 4.

## 5. Write an ADR when
A change sets or alters a limit, threshold, schedule, repeat interval, routing rule, credential path, or architecture choice. Skip it for pure restarts with no setting changed.

Path: `<runbook-or-vault-project>/adr/ADR-NNN-<slug>.md`, one file per decision, next sequential number.

```
# ADR-NNN: <title>
Date: <YYYY-MM-DD HH:MM CT>
Status: proposed | accepted | superseded by ADR-n
## Context
Symptom or need, evidence (commands + trimmed outputs, file:line), recent changes.
## Decision
Exact values (e.g. quota 200%, repeat_interval 4h, for: 10m).
## Alternatives considered
Each option and why not.
## Consequences and rollback
Effects, risks; exact undo command or backup path. For a service: where its data is and the last restore test.
## Review trigger
Metric/threshold or date at which to revisit.
```

## 6. Maintain
- Status starts proposed; set accepted only after the owner approves and the change is verified.
- Never rewrite an accepted ADR. Write a new one and mark the old "superseded by ADR-n".
- Link the ADR path in the task's history line.
- Close with `Shipped: ... · Verified: ... · Effect: ...`.

## Guardrails
- Drafts and read-only diagnosis only; no state change without the owner's per-action approval.
- No secrets, IPs, or hostnames in ADRs that leave the box; use placeholders (<host-a>, <ct-id>) in any shared copy.
- Never invent evidence; mark unverified items [VERIFY].

_Adapted from the sources in CREDITS.md. Rewritten in this team's words._
