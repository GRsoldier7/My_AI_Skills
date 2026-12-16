# Document shapes

Sections: how-to guide, migration guide, design note, incident write-up, API or settings reference, README, release notes, ticket.

The host document's own template wins over these shapes.

## How-to guide

The reader is in a hurry.

1. **Title:** the task and its scope.
2. **Before you start:** what must be in place, with a command that checks it.
3. **Steps:** numbered, one action each, with a command that can be pasted as it is. State what the reader should see after a step that can fail.
4. **Check that it worked:** the end state and the command that proves it.
5. **Undo:** how to go back, or "this cannot be undone".
6. **When it goes wrong:** the exact error text as the heading, then cause, then fix. Cheapest check first.

Rules:
- Mark each command that changes something live: `changes production`.
- Before a step that deletes or replaces data: a warning directly above it, a step that proves the backup can be read, and the target in brackets (`[database-name]`), so nobody pastes it by accident.
- When order matters, say what breaks in the wrong order.
- Unknown values stay in visible brackets: `[your-server-name]`.
- **Not run yet means draft.** Put "Draft: steps 3 to 5 have not been run" at the top. Remove it only after a real run.

## Migration guide

A how-to guide plus:
- A table from old to new: one row for each command, setting or behavior.
- An undo for each step, or the words "cannot be undone".
- The date when the old way stops, and what happens to those who are late.

## Design note

```markdown
# [What we propose]
Status: Draft | Owner: [role] | Covers: [...] | Does not cover: [...]

## Summary
[The proposal, what it gives, what it costs.]
## Problem
[With numbers and sources.]
## Proposal
[What changes and what stays the same.]
## Options we did not choose
[Each with its strongest argument, and why it still lost. Include "do nothing".]
## Costs and risks
[What gets harder. How we go back.]
## Open questions
[Each with an owner.]
```

Rules:
- Keep fact and proposal apart. "We measured" and "we propose" never share a sentence.
- Each requirement has a test that can fail. "Handles errors well" has none.
- A proposal does not say that a thing is decided. The decision gets its own record.

## Incident write-up

Write it after the problem is fixed. The reader is the person who meets something similar in a year.

```markdown
# [System]: [what people saw]
Date: | From first alert to fix: | Status: Draft

## Summary
[Who was affected and how much, the cause in one sentence, the state now.]
## Impact
[Numbers. "No data lost" only with what was checked.]
## Timeline
[Time with time zone, fact, source. No opinions here.]
## Cause
[How it broke, and which check should have caught it.]
## Wrong turns
[The fix that did not work, and why it looked right.]
## Actions
[Each with an owner (a role, not a person's name) and a check that shows it is done.]
```

Rules:
- No names and no blame. Name the missing check, not the person.
- Times come from logs. Mark a time from memory as "from memory".
- A cause you did not prove is "suspected cause".
- Keep it "Draft" until the document owner reviews it. After that, add dated notes only.

## API or settings reference

- Start with what holds for every call: address, sign-in method, data format, error format.
- One table row per item: name, type, required (yes, no, or "if ..."), default, allowed values, meaning.
- Read what really goes over the wire or what the program really reads. Class names and old docs are often wrong.
- Say what happens when a field is left out and when it is empty, if the two differ.
- List each error once, with its cause.
- Count the items in the system and in the document. Report both numbers.
- When the system makes its own reference (such as an OpenAPI file), link to it. Write only what it does not say.

## README

What it is and who it is for, in two sentences. Then the fastest way to get it running, how to check that it runs, where the settings are, and where to get help. Test: hide the product name. A stranger should still know what it does.

## Release notes

- Newest first, with dates. Changes that break something come first, each with what the reader must do.
- Write the effect on the user, then the cause.
- Three honest lists when they apply: known problems, still to do, left out on purpose.
- "Released" means live and checked. Otherwise say "merged, not released".

## Ticket

```markdown
Problem: [what goes wrong, for whom]
Outcome: [what is true when this is done]
Done when: [checks that someone else can run]
Not included:
Open: [each with an owner, or "no owner"]
Sources:
```

For a bug, add: exact error text, steps from a clean start, expected, actual, version. The title names the symptom. A guess about the cause is labeled as a guess.
