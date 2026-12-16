# Report shape

Lead with the decision. Keep passed checks to one line.

```
Decision: GO | GO with fixes | NO-GO
Page(s): <addresses>, checked <date and time>
Why: <one or two sentences>

Blockers
| What | Where | Evidence | Fix | Who |

Fix soon
| What | Where | Evidence | Fix | Who |

Changed since before: <worse, better, changed titles or addresses, or "no before file">
Passed: <count>
Not checked: <unknown links, Safari and Firefox, form sending, anything skipped>
Next check: <when>
```

## Example row

| What | Where | Evidence | Fix | Who |
| --- | --- | --- | --- | --- |
| Hidden from search | /pricing | `noindex, follow` in the robots tag | Remove the tag from the live template | Site builder |

## How to word a finding

- Say what a visitor or a search engine gets, then the detail.
- Give the exact text, address or number the check returned.
- One fix per row. If you do not know the fix, write "cause unknown" and the next step.
