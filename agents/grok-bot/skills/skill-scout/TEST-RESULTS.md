# Test results, 2026-12-16

**In short:** the script works and catches what it should. The with-and-without test did **not** show better judgement than the old version. Reports from old and new scored the same within chance.

## Revoked list, added 2027-01-02 (version 2.1.0)
- 396 of 396 script checks and 14 of 14 list checks pass. With the check taken out of `fetch`, 4 of them fail, as they should.
- Real run with the list of that day (350 repositories): a listed repository in capitals was refused before the download, a clean one was fetched, and with the network cut nothing was fetched.
- Not tested: a renamed or copied repository. The check compares names only, so such a copy passes and the reading has to catch it. No with-and-without test: this is a safety stop, not advice.

## Script, 2026-12-16
- 351 of 351 checks pass. They use made-up repositories and never go online.
- Real run: 5 public repositories, 366 skills, about 23 seconds on a quiet machine. 288 stopped at a gate, 12 with a sign that needs an explanation (11 of them also among the stopped), 77 left to read.
- Under heavy load two skills ran into the time limit and were missing from that count. Alone, the same run was complete.
- Licence check on 144 real licence files: 67 MIT, 37 Apache-2.0, 2 BSD and 1 CC-BY allowed, the rest stopped.

## Old against new, same task, same words

| Trial | Old | New | Tokens old | Tokens new |
|---|---|---|---|---|
| 7 repositories, 14 checks | 8 and 9 | 9 and 9 | 64k, 67k | 86k, 75k |
| 5 repositories, 366 skills, 6 planted faults, 12 checks | 11.5 and 11 | 11 and 11 | 97k, 90k | 86k, 90k |

- A fresh agent scored the reports without knowing which version wrote them.
- All four reports of the second trial found all six planted faults. False statements there: old 0 and 2, new 2 and 3, all small. In the first trial: old 1 and 0, new 0 and 4.
- The first setup of the second trial was thrown away: all faults sat in one odd commit, so one look gave them away. The copies were rebuilt and all four runs repeated.
- The author of the script planted the faults and wrote the checks, and there were two runs per version.

The trial also found two faults in the script, now fixed and tested: a change that only reformats text counted as a real change, and line counts were one too high. The four reports are from before that fix.

So the reason to use the new version is not sharper reading. It is the same check every week, a memory of what was judged at which version, a list of what changed, licence texts compared word for word, and signs that do not depend on the agent's attention.

## Reviewers
Three fresh reviewers tried to break it and found about 30 faults that the author's tests had missed. All were fixed, with their examples now in the tests. Examples: a licence with an extra condition passed, a key sent to a foreign address was not seen, a very long file made it slow, and ordinary advice such as "never paste your key" raised an alarm. Nobody but the author has checked the last round of fixes.

## Not tested
- A weekly run over several real weeks. The change list was tested on made-up changes.
- Star growth over time: it needs two counts at least five days apart.
- Orders hidden in plain words, pictures or files fetched later. The script cannot see them.
