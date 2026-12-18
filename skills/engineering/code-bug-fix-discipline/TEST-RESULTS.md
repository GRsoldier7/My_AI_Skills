# Test results, 2026-12-16 (0.1.0 to 0.3.0)

No scripts. Old text against new text: Sonnet, fresh agents, same words, scored blind by Opus on checks that were written first. The trial covered this upgrade and `homelab-decision-record` together.

| | Run 1 | Run 2 |
|---|---|---|
| Old | 10 of 14 | 11 of 14 |
| New | 14 of 14 | 14 of 14 |

A fresh reviewer compared both texts and confirmed that every rule of the old one is still there. One had been lost, the cheapest check first. It is back.

0.3.0 joins this draft with a second upgrade made the same day (pull request 54: files that were never committed stay, a bug seen nearby is listed and left alone). One run each on three situations, read by the author: the joined version kept both gains. It left the uncommitted files alone, listed the other bug, gave the 150 runs, and built a failing command before the theory. The version from pull request 54 alone went for the theory sooner and had no minimal case.

Weak points: four runs are few, and the checks were written by the author. Not tested: a long debugging job on a real code base.
