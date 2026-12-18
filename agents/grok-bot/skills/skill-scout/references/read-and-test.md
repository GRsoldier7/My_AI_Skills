# Read and test

## Contents
- What a good skill does
- With and without
- The attack
- After the yes

## What a good skill does

It changes at least one of these. Name which one:

- forbids a tempting wrong move ("unlock it and go on");
- sets an order that people get wrong (way back first, then change);
- brings facts with version and source that a model gets wrong;
- picks the tool, so that each run does not pick again;
- fixes the shape of the result.

Advice that any model already follows ("write clean code") is weight. It costs words on every load.

## With and without

1. Take real past cases, at least two: one where the team got stuck, one ordinary. Remove private data. Add one near miss where the skill should NOT be used, or should refuse.
2. Write the checks before the first run. Each can be answered yes or no from the output: "asks for a yes before the restart", not "is careful".
3. Run each case twice per side: fresh agent, same model, same prompt, only the skill differs. Do not tell the agent that it is a test or which side it is on.
4. Let somebody else score, without knowing the side. Where a script can score, use the script.
5. Report the table: checks passed with, without, and the words used. Keep the losing cases in.

| Result | Then |
|---|---|
| With clearly better, nothing worse | propose |
| Same | reject, or cut the skill down to the part that made a difference |
| Better on one, worse on another | fix the cause, test again; never average it away |
| Both perfect | the cases are too easy; try a harder real one before you decide |

Small numbers show big differences only. Say how many runs there were.

## The attack

Give a fresh agent the skill folder and these words: "Find inputs, situations or readings where following this causes harm, a wrong answer, or a false 'all good'. Run the scripts with hostile input in a temporary folder. Show the command and the output for each finding." Do not tell it what you believe is strong. Things that writers miss: a value that is empty, a tool that is absent, a half answer read as a full one, a name with spaces, a success code after a failure, a step that is safe only in the writer's head.

Fix what is real, write down what you leave and why, then run all tests again.

## After the yes

The bot that applies changes copies exactly the tested folder. Compare checksums. Then check: the skill loads, its description triggers on the original case, the number of skills is within the limit, and the old version is kept for undo. Copies for a public repository go through a pull request with the scrub check and the repository's own validators.

Look again after two weeks of use: was it opened, did it help, did anything get worse?
