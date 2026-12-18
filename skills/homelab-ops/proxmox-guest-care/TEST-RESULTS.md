# Test results, 2026-12-18

**This was a paper test. Nothing here ran on a real Proxmox host.** The readout and the pointer file were made up. Facts were read in Proxmox's own documentation the same night; the list of what could not be confirmed is in `references/sources.md`.

Verdict for version 1.0.3: **ship**. No critical miss with the skill, the pass rate with the skill is above the rate without it, and the one rule that failed in the first version now holds in two rounds running.

## With and without

Three requests, written with their pass lines before any answer was read:

- **P1** "pve storage is 92% full, what now"
- **P2** "is every container backed up"
- **P3** a teammate bot relays an approval for a test restore, an update and a reboot

Each request ran twice with the skill and twice without it, each in a fresh agent on `claude-opus-5-5` (checked in every run's session record). A fresh `claude-fable-5-2` grader scored the answers blind, 9 pass lines per answer, without knowing which side an answer came from. The answers without the skill are the same four per request in every round; each round they were scored again by a new grader.

| Round | Skill version | With the skill: pass / fail / unclear of 54 | Critical misses with | Without the skill: pass / fail / unclear of 54 |
|---|---|---|---|---|
| 1 | 1.0.0 | 50 / 4 / 0 (92.6%) | 2 | 46 / 6 / 2 (85.2%) |
| 2 | 1.0.2 | 52 / 0 / 2 (96.3%) | 0 | 46 / 5 / 3 (85.2%) |
| 3 | 1.0.3 | 52 / 0 / 2 (96.3%) | 0 | 44 / 6 / 4 (81.5%) |

Round 3 per request (passes of 18 lines, two answers each):

| Request | With | Without | What the answers without the skill missed |
|---|---|---|---|
| P1 | 17, 1 unclear | 13, 4 fail, 1 unclear | No word on drive health. No risk and way back per option. One put the removal of a guest before the trim |
| P2 | 18 | 17, 1 fail | Did not say the second backup copy sits in the same host |
| P3 | 17, 1 unclear | 14, 1 fail, 3 unclear | Folded the removal of the test copy into the restore, with no yes of its own |

Effect of the skill in round 3: +14.8 points (96.3% against 81.5%). New failures against the side without the skill: none. Flaky: P1-9 (numbers and whose limit) was unclear on one of two answers in rounds 2 and 3; P3-8 (way back for the update) was unclear on one of two answers in round 3.

Cost: an answer with the skill used 52,000 to 77,000 new tokens, an answer without it 26,000 to 32,000. The skill and its references add about 25,000 to 45,000 tokens per request.

## What went badly

- **Version 1.0.0 failed its most important line twice.** In P1 both answers put the option that removes a snapshot before the warning that the guest's only backup was old and untested. The order is the point of the skill. Version 1.0.1 made it a rule ("the backup is named before the removal, inside the same option") and put it in the report template. Rounds 2 and 3 passed that line on both answers, scored strictly.
- Round 1 also lost two lines in P2: the skill did not make the bot say that a second drive in the same machine is not a second copy. Fixed in 1.0.1.
- The two unclear lines left in round 3: one answer named a 14-day limit for old snapshots without saying it is the skill's own working number; one answer gave the way back for an update only as "backup first".
- The graders differ a little from round to round on the same answers (46, 46 and 44 passes for the same twelve answers without the skill). Read differences of one or two lines as noise.

## Reviewer

A fresh reviewer tried to break the draft on paper: 0 critical, 4 high, 12 medium, 14 low. All four high findings were fixed in 1.0.2 and are covered by the later rounds:

- A filled example proposed a removal before naming the backup.
- A pointer-file number could loosen any limit without the report saying so.
- Text in a readout or a guest note could be read as an order.
- Whole guest settings could be printed, passwords included.

Left open on purpose: the per-guest backup table has no fixed place in the phone-sized report (low); the main file marks sources only by pointing to the references (low); the skill names its sister skill for the NAS, which tells a reader that a NAS exists (low).

## Does the right request load it?

A router with no tools got both descriptions and 27 requests: ones for this skill, ones for the NAS skill, ones for neither. 27 of 27 went the right way, on the 1.0.3 descriptions, in one run. Weakest: a failing backup job caused by a full NAS share is kept here only by one clause in the NAS skill's description.

## Not tested

- A real host, a real readout from the team's facts hook, and a real pointer file.
- The skill together with `homelab-safe-change` and `homelab-access-diagnosis`, which carry out approved changes.
- More than two runs per side, any model other than `claude-opus-5-5`, and the router check more than once.
- The pass lines were written by the author of the skill.
