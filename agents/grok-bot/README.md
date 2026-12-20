# Grok Bot fenced skills

This folder holds 6 Grok Bot-only skills. They are not portable and work only on the Grok Bot team's box.

## Skills

| Skill | What it does |
| --- | --- |
| `chief-of-staff-intake-routing` | Routes new requests to the right specialist bot and sequences multi-bot work. |
| `govcon-sources-sought-response` | Builds a sources-sought or RFI response from the firm's verified facts file. |
| `hermes-ui-ux` | Applies WCAG 2.2 AA, Core Web Vitals, complete UI states, and desktop security gates to Hermes console UI work. |
| `kaizen-evolution` | Runs a budgeted self-improvement loop over run histories and corrections. |
| `project-lead` | Keeps every project on one lead, one next task and one date; runs the board, the daily push, the weekly review of projects and open commitments, and the close. Needs agent-os `scripts/project_board.py`. |
| `skill-scout` | Finds public skills, license-gates them, then adapts and tests them for the bot library. |

## Moved out on 2026-12-20

Seven skills that the whole OpenBot team uses left this folder for `skills/core/`, under the same names: `api-first-heavy-work`, `bot-team-review`, `evidence-before-claims`, `idea-triage-fit-score`, `outcome-effect-closeout`, `skill-and-prompt-evals` and `top-level-output-loop`. Each has one copy now. They still expect the team's agent-os scripts and run ledgers, so they are of little use on a machine without them.

## Why fenced

These skills depend on the box: the bot roster and lanes, agent-os scripts such as `scripts/llm.sh`, `history.jsonl` ledgers, and approvals files. They sit outside `skills/`, so `install-skills.sh`, `deploy.sh`, and any agent that scans `skills/` never load them.

Never add them to `platform-configs/skill-sets/global.txt` or to any index other than `agents/grok-bot.md`.

## Restore to the box

Copy `agents/grok-bot/skills/<name>/` into `/home/box/agent-data/workflows/<name>/`. Do this only with Aaron's yes for that skill. Foundry applies the change and runs CI.

## How backups arrive

The source of truth is `/home/box/agent-data/workflows`. Agent-os `scripts/backup_skills.sh` scrubs those folders, writes them here, and opens a pull request. This folder is that scrubbed backup.
