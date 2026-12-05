---
name: obsidian-vault-architect
description: |
  Expert Obsidian PKM architect who designs, audits, and evolves vaults for life management, and builds the automations around them. Covers PARA/GTD folder structure, Dataview queries, Templater templates, plugin setup (Tasks, QuickAdd, Calendar, Remotely-Save), cross-area task visibility, plus n8n workflows, webhooks, Python scripts and API integrations that write to or read from the vault. Use when designing vault structure, writing or fixing Dataview queries, creating templates, building dashboards, or when you want to automate something in or around Obsidian, sync tasks with external tools, auto-create daily notes, ingest files or data into the vault, or schedule vault operations. Trigger phrases: obsidian structure, dataview query, templater, vault design, obsidian dashboard, quickadd, obsidian automation, connect obsidian to, n8n obsidian, obsidian webhook, auto-generate note, obsidian pipeline.
metadata:
  author: aaron-deyoung
  version: "1.1"
  domain-category: product
  adjacent-skills: life-os-designer, obsidian-project-organizer, database-design
  source-repo: GRsoldier7/My_AI_Skills
  last-reviewed: "2026-12-04"
---

# Obsidian Vault Architect — Expert Skill

## Vault Architecture Principles

**Principle 1: Capture is sacred, organization is optional at capture time.**
Inbox first. Process later. Never let friction block capture.

**Principle 2: Structure serves queries, not aesthetics.**
Every folder and tag choice should answer: "What Dataview query does this enable?"

**Principle 3: Templates are the operating system.**
A good template makes the right behavior automatic. A bad one makes it bureaucratic.

**Principle 4: One task format, always.**
`- [ ] Task description [area:: x] [priority:: A] [due:: YYYY-MM-DD]` — never deviate, never extend without updating all queries.

## Canonical Vault Structure (Aaron's Life OS)

```
Homelab/
├── 00_Inbox/              ← Uncategorized capture zone (process weekly)
├── 000_Master Dashboard/  ← Mission Control + per-area dashboards
├── 01_Work/               ← Parallon BAM role notes + tasks
├── 02_Consulting/         ← Client engagements, proposals, deliverables
├── 03_Business/           ← Startup ventures, product ideas, revenue tracking
├── 04_Personal/           ← Life admin, family, goals, finance
├── 05_Faith/              ← Spiritual practice, prayer, reflection
├── 06_Health/             ← Biohacking, supplements, biomarkers, workouts
├── 07_Projects/           ← Cross-area projects with own notes
├── 08_Resources/          ← Reference material, research, guides
├── 09_Archives/           ← Completed projects and old notes
├── 05_Templates/          ← All Templater templates
└── _meta/                 ← Vault changelog, plugin config notes
```

## Dataview Query Patterns

### Task Dashboard — Overdue (all areas)
```dataview
TASK
WHERE !completed AND due < date(today)
SORT due ASC
```

### Task Dashboard — Today by Area
```dataview
TASK
WHERE !completed AND due = date(today) AND area = "consulting"
SORT priority ASC
```

### Project Status Board
```dataview
TABLE project-status, area, due, priority
FROM "07_Projects"
WHERE project-status != "archived"
SORT due ASC
```

### Weekly Completed Tasks (for Weekly Review auto-population)
```dataview
TASK
WHERE completed AND completion >= date(today) - dur(7 days)
SORT completion DESC
```

### Cross-area Overdue with Context
```dataview
TASK
WHERE !completed AND due < date(today)
GROUP BY area
SORT due ASC
```

## Templater Patterns

### Dynamic Daily Note
```javascript
// Auto-pull today's priorities from overdue + due today
<%*
const today = tp.date.now("YYYY-MM-DD");
tR += `date:: ${today}\n`;
tR += `energy_level:: \n`;
tR += `focus_theme:: \n`;
%>
```

### Quick Project Scaffold
```javascript
<%*
const projectName = await tp.system.prompt("Project name?");
const area = await tp.system.suggester(
  ["work","consulting","business","personal","faith","health"],
  ["work","consulting","business","personal","faith","health"]
);
tR += `project:: ${projectName}\narea:: ${area}\nproject-status:: active\n`;
%>
```

## Plugin Configuration Recommendations

### Tasks Plugin
- Global filter: `#task` (optional — inline fields preferred)
- Due date format: `YYYY-MM-DD`
- Global task filter: none (use inline fields)

### QuickAdd
- **Capture Task** macro → appends to today's Daily Note with full inline field format
- **New Project** macro → runs Project Scaffold template in `07_Projects/`
- **Inbox Note** macro → creates timestamped note in `00_Inbox/`

### Remotely Save
- Sync target: your preferred cloud (OneDrive/S3/Dropbox)
- Schedule: on-close + every 30 minutes
- Conflict resolution: newer-wins

## Anti-Patterns

1. **Nested tags instead of inline fields** — `#work/consulting/active` is unqueryable in Dataview. Use `[area:: consulting]` instead.
2. **One giant MOC** — Map of Content files that become 200+ link dumps. Each MOC should have <20 links with descriptive context.
3. **Templates that require editing** — If you have to delete placeholder text every time, the template is friction, not flow.
4. **Orphaned notes** — Notes not linked to any dashboard or MOC become vaultrot. Monthly: `FROM "" WHERE length(file.inlinks) = 0`.

## Quality Gates
- [ ] Every life area has a dedicated dashboard with working Dataview queries
- [ ] `00_Inbox/` exists and is processed weekly
- [ ] Task format consistent: `[area::] [priority::] [due::]` on all tasks
- [ ] Weekly Review template auto-populates from vault data (not typed from memory)
- [ ] All templates use Templater dynamic fields, not static placeholders
- [ ] Vault structure maps 1:1 to actual life areas being tracked

---

## Automation and Integrations (merged from obsidian-automation-architect)

Design the vault structure and canonical formats first, then add automation that writes to the vault. Automation writes must follow the vault's canonical task and frontmatter formats. The vault path always comes from the environment variable OBSIDIAN_VAULT_PATH.

### Integration Architecture Overview

```
External World
     │
     ▼
[Trigger Layer]  — n8n schedules, webhooks, API events, file watchers
     │
     ▼
[Transform Layer] — Python scripts, n8n nodes, data normalization
     │
     ▼
[Vault Layer]    — Markdown files, frontmatter, inline fields
     │
     ▼
[Query Layer]    — Dataview reads, dashboard renders, Claude reads via MCP
```

### Obsidian File Interface

All automations write standard Obsidian markdown. The vault is just a folder of `.md` files — no special API required.

#### Standard Note Format for Automated Notes
```markdown
---
created: {{ISO_TIMESTAMP}}
source: {{automation-name}}
area: {{area}}
type: {{note-type}}
---

# {{Title}}

{{content}}
```

#### Task Injection Format
```
- [ ] {{task_description}} [area:: {{area}}] [priority:: {{priority}}] [due:: {{YYYY-MM-DD}}]
```

### n8n Workflow Patterns

#### Pattern 1: Daily Note Auto-Creation (Schedule Trigger)
```
Cron (6am daily)
→ Read template file (filesystem node)
→ Replace {{date}} placeholders
→ Check if today's note exists (filesystem: file exists)
→ Write file only if not exists (filesystem: create file)
→ Path: Homelab/daily/{{YYYY}}/{{MM}}/{{YYYY-MM-DD}}.md
```

#### Pattern 2: Email → Inbox Note (Gmail Trigger)
```
Gmail Trigger (starred emails)
→ Extract subject + body + sender
→ Format as Obsidian note (set node)
→ Write to Homelab/00_Inbox/{{timestamp}}-{{subject-slug}}.md
→ Send confirmation (Gmail: send)
```

#### Pattern 3: Consulting Time Log (Webhook)
```
Webhook POST /log-time
Body: {client, hours, description, date}
→ Validate payload
→ Append to Homelab/02_Consulting/{{client}}/Time-Log.md
→ Update monthly summary note
→ Return 200 OK
```

#### Pattern 4: Health Data Ingestion (Scheduled)
```
Cron (daily at 11pm)
→ Call health API (Oura/Garmin/etc.)
→ Extract sleep, HRV, steps
→ Format as Dataview-compatible frontmatter
→ Write/update Homelab/06_Health/Daily/{{date}}.md
→ Append to weekly summary
```

#### Pattern 5: Task Sync — Todoist → Obsidian (Webhook)
```
Todoist webhook (task completed)
→ Filter by project label
→ Mark corresponding Obsidian task as complete
→ Append completion date
OR
Todoist webhook (task created)
→ Add task to correct Obsidian area daily note
```

### Python Vault Scripts

#### Write Note to Vault
```python
from pathlib import Path
from datetime import datetime

VAULT_PATH = Path(os.environ["OBSIDIAN_VAULT_PATH"])

def write_vault_note(
    folder: str,
    filename: str,
    content: str,
    frontmatter: dict | None = None
) -> Path:
    note_path = VAULT_PATH / folder / filename
    note_path.parent.mkdir(parents=True, exist_ok=True)

    fm_lines = ["---"]
    if frontmatter:
        for k, v in frontmatter.items():
            fm_lines.append(f"{k}: {v}")
    fm_lines += ["---", ""]

    full_content = "\n".join(fm_lines) + content
    note_path.write_text(full_content, encoding="utf-8")
    return note_path

def append_task_to_daily(
    task: str,
    area: str,
    priority: str = "B",
    due: str | None = None
) -> None:
    today = datetime.now().strftime("%Y-%m-%d")
    year = datetime.now().strftime("%Y")
    month = datetime.now().strftime("%m")

    daily_path = VAULT_PATH / "daily" / year / month / f"{today}.md"
    due_str = f" [due:: {due}]" if due else ""
    task_line = f"- [ ] {task} [area:: {area}] [priority:: {priority}]{due_str}\n"

    with open(daily_path, "a", encoding="utf-8") as f:
        f.write(task_line)
```

#### Scan Vault for Overdue Tasks (Cron Job)
```python
import re
from pathlib import Path
from datetime import date

def find_overdue_tasks(vault_path: Path) -> list[dict]:
    overdue = []
    task_pattern = re.compile(
        r"- \[ \] (.+?) \[area:: (\w+)\].*?\[due:: (\d{4}-\d{2}-\d{2})\]"
    )
    for md_file in vault_path.rglob("*.md"):
        for line in md_file.read_text(encoding="utf-8").splitlines():
            match = task_pattern.search(line)
            if match:
                task_text, area, due_str = match.groups()
                due_date = date.fromisoformat(due_str)
                if due_date < date.today():
                    overdue.append({
                        "task": task_text,
                        "area": area,
                        "due": due_str,
                        "file": str(md_file)
                    })
    return overdue
```

### MCP Obsidian Integration

Install `mcp-obsidian` to give Claude direct vault access:
```json
// Claude Code settings.json
{
  "mcpServers": {
    "obsidian": {
      "command": "npx",
      "args": ["-y", "mcp-obsidian"],
      "env": {
        "VAULT_PATH": "<set from OBSIDIAN_VAULT_PATH>"
      }
    }
  }
}
```

This enables Claude to: read notes, search vault content, write new notes, update existing notes — all from conversation.

### Automation Anti-Patterns

1. **Writing Directly to Open Notes** — n8n/scripts should never write to a note currently open in Obsidian. Use append-only patterns or write to new files.
2. **Non-Idempotent Automation** — Running a daily note creation script twice should not create duplicates. Always check file existence first.
3. **Hardcoded Vault Paths in Scripts** — Use env vars: `OBSIDIAN_VAULT_PATH`. Vault location changes break everything.
4. **Writing Without Backup** — Before any bulk vault operation, ensure Remotely-Save has synced in the last hour.

### Automation Quality Gates
- [ ] All automation writes use idempotency check (file exists? skip)
- [ ] Vault path stored in env var, not hardcoded
- [ ] n8n workflows have error handling and notification on failure
- [ ] All automated notes follow standard frontmatter format
- [ ] Task injection uses the canonical inline field format
- [ ] MCP Obsidian installed for direct Claude-vault interaction
