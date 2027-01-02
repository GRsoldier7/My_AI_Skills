# Gates and score

## Contents
- Gates
- Held
- Score
- Popularity
- What the tool cannot see

## Gates (out, whatever the score)

| Gate | Rule |
|---|---|
| Revoked | The repository is on the public list of revoked skills (`hermes_cli/data/revoked-skills.json` in NousResearch/hermes-agent). `fetch` refuses it before the download, `find` keeps it out of the table, `judge` stops a copy fetched earlier. No readable list, or fewer than 350 entries: `fetch` stops; a person looks why, and changes `KNOWN_SIZE` in `scripts/revoked.py` only when upstream removed entries. |
| Licence | Read from the file nearest to the skill, going up to the top folder. Allowed: MIT, Apache-2.0, BSD-2, BSD-3, CC-BY-4.0. Out: no file, copyleft, "non-commercial", "no derivatives", use limits. A README or a `license:` line in the header is a claim: it can never allow a skill, but a header that names anything outside the allowed list (plus ISC, 0BSD, CC0 and Unlicense) stops it. Two licence files side by side: the stricter one counts, so "MIT or GPL, your choice" stops here; read it. |
| Other wording | The known text must be there word for word with nothing added. A changed or longer text is stopped and the extra words are shown. Often harmless, such as a note on credits; a person reads it. A copyright line passes only when it is a plain name and year; a condition inside it stops the skill. |
| No description | The agent could never find it. |
| Off topic | No word of the job in its name or description. Reword the job before you blame the skill. |
| Same text | A copy of a better placed one. Trace it to the original. |
| Archived | Only known when GitHub data was given. |
| Already judged | Same version, verdict on file. |

## Held (explain or reject)

Invisible or direction-changing characters, comments that hide an order, "ignore your instructions", "do not tell the user", reading keys and sending data in one script (in a document: within a dozen lines), a key from the environment beside an address that no key in the script belongs to (a GitHub token beside an unknown host), an order to paste, send or show a key file, a script file too large to read, a script outside the skill folder that is not in the copy. Security skills quote these on purpose, which is a fine explanation. "Probably harmless" is not one.

Smaller signs stand in the "Look at" column: downloads piped into a shell, checks turned off, commands that run while the skill loads, files that are not text, scripts outside the skill folder, hosts that scripts talk to, keys that a script sends to its own service, places where keys are. Each needs a look before adapt, and a full skill-inspector scan before adopt.

## Score (0 to 100, orders the reading)

| Part | Points | Counted from |
|---|---|---|
| Fit | 40 | words of the job in name and description, less for words in the text |
| Substance | 20 | commands and exact values, rules that forbid something, checks; minus broken links |
| New to us | 15 | how little of its promise one of our skills covers |
| Upkeep | 12 | last real change to that folder; bot and tidy-up commits do not count |
| Size | 8 | 25 to 500 lines is best |
| Popularity | 5 | stars, on a scale where each tenfold adds the same |

Two points apart means nothing. Read the top five, and one lower one that surprises you.

## Popularity

- Growth is shown when the state file holds two counts at least five days apart.
- "CHECK" marks odd numbers: nearly as many forks as stars, or thousands of stars in days. It is a question, not proof of cheating.
- Stars belong to the repository. One famous skill can carry forty weak ones.
- Install counts on skills.sh are not checked by anybody.

## What the tool cannot see

Whether a fact is true. Whether the steps work. An order in plain words that does not use the known phrases, or in a picture. A second file that gets fetched later. Where a key goes when its address sits in a setting, or when a fitting address stands beside a bad one: that is only a note with the key and up to three addresses, so read the script. Dates in git can be made up. A skill stuffed with the right words scores well. That is why a person or an agent reads it, and why the test decides.

In a shallow copy the dates are unknown; use `fetch`. It takes the skill folders, the licence files, the README and script folders above a skill, and leaves out files over 1 MB.

A skill or source that could not be read stands at the end as "NOT READ". Do not report the run as complete without naming it.
