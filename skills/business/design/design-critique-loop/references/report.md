# The report

## States

| State | Use it when | Needs |
| --- | --- | --- |
| PASS | You looked or measured, and it is right | The shot or the number |
| FAIL | You looked or measured, and it is wrong | The shot, the element, the cost |
| N/A | The page has no such thing | One line that shows it: "no form on this page" |
| WAIVED | The owner accepts the fault | Who said so and when. The builder can never waive |
| UNVERIFIED | Not looked at, the shot is missing, or the tool failed | The reason and how to check it |

A check without a state counts as UNVERIFIED. Never turn "I expect it works" into PASS.

## Form

```
Verdict: ship | fix first | needs a new direction | no change needed
Page and sizes: <address>, 1440 and 390 in full, 320/768/1024 first screen
For: <who> who should <one action>. Kept: <brand parts that must stay>

1. <screen, element>: <what it costs the visitor>. Cause: <…>. Fix: <…>. Before/after: <pair>. State: PASS
2. …
3. …

Second reviewer (blind): new version won <n>, lost <n>, no difference <n>. Verdict: <…>
Got worse: <nothing | what>
Later: <one line each>
Not checked: <Safari, real phone, …>
```

For a review without changes, leave out the before/after and the second reviewer, and give each fault the state FAIL.

Show the owner the two or three pairs that matter most, not the whole folder. Keep `before/`, `after/` and the names until the change is merged: the next round starts from them.
