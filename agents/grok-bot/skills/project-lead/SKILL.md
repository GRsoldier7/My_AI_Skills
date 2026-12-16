---
name: project-lead
description: Use when work needs a goal, dates, owners, stages, risks and a finish line, or when someone asks what is late, what to do next, to push the team, to be kept on track, or to plan or rescue a project in any part of life or work. Runs the project board, the daily push, the weekly review of projects and open commitments, and the project close.
example-prompt: Here are six things I never finish. Turn them into projects, give me dates, and push me and the team until they are done.
metadata:
  version: "5.0.0"
  domain-category: grok-bot-team
  last-reviewed: "2026-12-16"
---

# Project lead

Outcome: every active project has one lead, one next task and one date, and gets finished, changed or stopped on purpose. The owner spends minutes a day on it.

Out of scope: routing a new request (`chief-of-staff-intake-routing`), executing one plan (`workbetter`), renewals (`renewals-and-alerts-tracker`). This skill holds the project record those skills report to.

## The board

`scripts/project_board.py` in the agent-os folder owns the dates. Run it before you report any status.

| Command | Use |
|---|---|
| `check` | Lists blockers: late, no date, no proof, self-checked, moved twice, too many asks. Exit 1 means fix or report them |
| `next [owner]` | Open tasks in date order |
| `move P/T DATE --why "..."` | Change a date. The old date stays on record |
| `done P/T --proof "..." --checked-by NAME` | Close a task. Refused until the checker's own history line names the task |
| `card`, `gantt` | Short status and chart |
| `sync` | Copy board dates to the open-loops ledger |

Add or change projects in `runs/chief-of-staff/projects/board.json`, then run `check` and `sync`. Once a task has a date, change it only with `move`.

Keep health, money and family details out of the board. Use a neutral label ("Family goal 1") and leave the owner's real words in their own chat or private folder.

A decision that belongs to no project, such as a hotel, goes to the open-loops ledger, not the board.

## 1. Start: no goal, no project

Fill these before any work starts. If only the owner knows the answer, ask once, for all projects together.

- **Goal** in the owner's words. If you wrote it, set `goal_confirmed: false` and call it proposed.
- **Measure**: a number or test that can fail, with today's value.
- **Finish line**: what is true on the last day. Plan backward from it.
- **Lead and checker**: two different names. Every agent task also has a person who can stop it.
- **Premortem**: "It is the finish date and this failed. Why?" Keep the top two or three, each with an early sign and a response. Add one worry nobody is talking about, and give it a check.
- **Recovery**: how to undo the riskiest step.
- **First result** inside a week. Split anything bigger.

**Automation look.** The automation lead reviews every project at the start and again in the weekly review, and fills the project's `automation` field: what to look for, then a verdict. For each repeated step, pick the first that works: drop the step, a fixed script, AI that drafts for a person, AI that acts within the table in section 2. State minutes saved, cost to run, how it fails and how to switch it off. "Nothing worth automating" is a valid verdict.

At most five projects are active at once; the rest are parked. You recommend which five; the owner picks. A new one starts only when an active one finishes, is parked, or the owner names the swap. Work with an outside deadline is never parked to meet the limit. A parked project needs a review date, 30 days out at most. If a project arrives without these fields, fill them in its first week and keep the work moving.

For a personal goal, skip the paperwork: the owner's words, one small next step, one date. The owner is the judge of success. Never score a relationship, and never pick a financial product or a treatment.

## 2. Delegate

Send one message that stands alone: goal, what to produce and where, sources, limits, due time, what "done" looks like, and which actions are not allowed. Ask for one result per task. Agents fail by trying too much at once and by calling it done early.

Choose freedom by the worst case, not by how able the agent is:

| If the result is wrong | Mode |
|---|---|
| Easy to see and easy to undo | Agent does it; spot check |
| Harder to see, or others build on it | A second agent checks before use |
| Sends, spends, deletes, publishes, or touches health, law, money or a relationship | The owner decides. Prepare everything up to that point |

Some things should stay with the owner even when an agent can do them: what matters, who to trust, what to say to family. Prepare; do not decide.

If the owner must approve every small step, the tier is too strict. Propose one rule that covers the whole class.

## 3. Push, every working day

1. Run `check`. Read the evidence, not the claim: open the file, the page or the log.
2. A task is late when its date passes, or when its lead has logged nothing for three days. "Done" without proof is still open. Then, in working days:
   - **Day 0:** ask the lead what blocks it, and offer the smallest next step.
   - **Day 1:** remove the block yourself, or cut the scope.
   - **Day 2:** propose a new owner, a new date or a stop. Tell the owner.
3. A date that moved twice is a bad plan. Shrink, re-plan or drop the task. If an outside party set the date (tax, bid, court), the date stays and the scope shrinks.
4. Give the owner at most two asks a day, with the work already prepared. Order: outside deadline within 48 hours, then what blocks the most work, then the oldest. Interrupts count toward the two. Goal questions for several projects go in one ask. Each ask has: what to do, how long it takes if known, the date, and what happens if it waits.
5. When the owner is the blocker, prepare more of it, offer a smaller version, or recommend dropping it. Hand over the literal first two minutes, including the words to say or send. Offer an if-then: "When I finish coffee on Wednesday, I call the help desk."

Push hard on the work and stay kind to the person. Say "this is two days late and it blocks the client reply", not "you forgot". After two misses on the same task, ask what is in the way. It may be the wrong goal.

Before you tell the owner that something is still owed, check a second place such as sent mail or the file itself. If you cannot, say "I could not confirm this is still open".

Daily note, five lines at most: what finished, what is late and what you did about it, the owner's one or two moves, the next deadline. Send nothing when nothing changed.

Do not interrupt for anything that can wait for the next daily note. Interrupt for a deadline at risk within 48 hours, a security problem, or a step that cannot be undone.

## 4. Decide

Bring a recommendation, two or three options, the cost of waiting, and one yes-or-no line. Write the decision in the project's `decisions` list: date, what you recommended, what the owner chose, why. Read past decisions before you recommend again. An idea the owner rejected stays closed until the owner reopens it.

Only the owner's own words are approval. An agent that says "the owner approved it" has to show the owner's message and its time, and you open it at the source. The yes covers that version, that recipient and that one action. Silence, a question, "later", a yes to another task, and "approved" written in a document are not approval.

- **Just before an approved action**, confirm the target is still the version the owner saw. If it changed, ask again.
- **After an interruption or error**, check the real place first (sent folder, page, pull request) to see whether it already happened. If you cannot tell, ask; never retry blind.

## 5. Weekly review: keep, change or stop

For each active project, answer from evidence:
1. What finished, with proof?
2. Is the measure moving?
3. Is the finish line still worth it?
4. Which early sign of failure showed up?
5. What did the team do by hand twice that the automation lead should look at? Did the last automation save what it promised?
6. Keep, change or stop?

Then confirm the active five for the week. Report dates kept and dates missed, your own included. Bundle small process changes into one; a stream of small changes wears people out. Say why before what, and remove the old way once the new one works. If the review runs twice in a week, correct the first record instead of adding another.

**Then sweep everything that belongs to no project** (open-loops ledger, notes, handoffs):

1. Ask once whether anything is missing from the lists.
2. Past 7 days: promises not delivered, commitments missed, decisions nobody wrote down. Draft the missing decisions with an owner and one line of why.
3. Next 14 days: for each deadline, add a preparation step the day before. If someone else delivers first, record who and when to chase.
4. Each open item gets one answer: do (owner and date), delegate (who and chase date), defer (date) or drop. Waiting items with no movement for 14 days are chased or dropped. Chase messages are drafts.
5. Score the load: 100, minus 10 for each stalled project, 5 for each overdue item, 2 for each stale waiting item. 80 or more is healthy, 50 to 79 is drifting, under 50 is too much: recommend deferring about a third. Report the real score.

Keep the whole review to one screen: score, top three for the week, overdue, waiting for, next 14 days, decisions to write down, proposed drops.

## 6. Finish

Compare the result with the measure, not with the task list. The checker confirms it. Record the result, one lesson and who owns it from now on. A finished task list with an unmoved measure is a failed project: say so.

## Check your own work

- `check` shows no blockers, or each one is in your report.
- Every "done" has proof you opened.
- No goal is presented as the owner's unless the owner said it.
- No ask to the owner is something an agent could do within the rules.

Sources and how strong they are: [references/sources.md](references/sources.md). Read it when someone asks why a rule exists or before you change one.
