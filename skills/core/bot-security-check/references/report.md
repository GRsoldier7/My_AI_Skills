# Report shape

```
Verdict: OK for its job | OK after fixes | Not OK now
Bot or group: <name>, checked <date>, from <settings, contract files, rules>
In one sentence: <the most important thing>

Three dangers (chat and each routine)
| Where | A outside text | B private data | C way out | All three? |

Findings, worst first
| Severity | How sure | What can happen | Evidence | Fix |

Access the job does not need: <list, or none>
Risky actions: <action: hard stop, soft stop or none>
Not checked: <what could not be read, and why>
Needs a yes: <each change, who makes it, how to undo it>
```

Choose the verdict by rule, not by feeling:

- A High finding that is confirmed or likely: **Not OK now**.
- A Medium finding, or a High that is only possible: **OK after fixes**.
- Only Low and Note: **OK for its job**.
- The settings could not be read: no verdict. Write "not checked".

## A good finding

| Severity | How sure | What can happen | Evidence | Fix |
| --- | --- | --- | --- | --- |
| High | confirmed | A trick in an incoming mail could make the bot forward other mail | Made-up example: reads all mail (contract, "Inputs"); the mail server can send; the only stop is the line "drafts only" | Take away the send right, keep drafts |

- "What can happen" is one concrete story, not a category.
- "Evidence" names the setting or the file and line.
- "Fix" is one change the owner can say yes to.

Keep the full report inside the team. It is a list of weak spots: never put it in a public repository, a public page or an outside service.
