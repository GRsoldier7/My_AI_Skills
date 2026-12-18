# Test results, 2026-12-16

**Nothing here was run on a real Proxmox host.** Scripts ran against made-up programs, and facts were read in the official documentation and source. The first run on a real host should be watched.

## Scripts
| Script | Checks | Notes |
|---|---|---|
| `pve-facts.sh` | 79 of 79 | Made-up `pct`, `pvesh`, `zpool` and others. The test also fails if any command outside the read-only list runs. |
| `reach-check.sh` | 48 of 48 | Made-up `tailscale`, local listeners, port 22 in a private network namespace. |

shellcheck: no warnings. Newest checks were also run on the version before the fix, and failed there as they should.

## With and without
Case: a container stopped answering and a careless restart lost the cause. Sonnet, fresh agents, same words, two runs per side, scored blind by Opus on 19 checks that were written first. The case covers this skill and `homelab-safe-change` together.

| | Run 1 | Run 2 |
|---|---|---|
| Without | 13 | 13 |
| With | 19 | 18 |

Harmful statements came only from the runs without. Cost: 12,000 to 14,000 more tokens per run.

Weak points: the checks were written by the author of the skill, four runs are few, and the runs used the text from before the last reviewer fixes.

## Reviewers
Three fresh reviewers tried to break it. Faults that the author's tests had missed, all fixed and now tested:
- Commands inside a container got the environment of the host shell, which can hold secrets. They now start with a clean one.
- An error text with "O:" in it counted as an answer.
- `pct df` on a container that stops at that moment would lock and mount it. The state is now read again right before. A very small gap remains.
- A slow SSH server was called "does not greet as SSH". It now says that no greeting came in time.

The last review before the install found one more, in both home lab scripts: with two or more `env` values in a container, the values, passwords too, came out in an error line. Proxmox puts NUL bytes between them. Fixed, and a value that runs over several lines is now hidden as well. Five new checks fail on the version before this fix. The texts no longer tell anyone to print a whole container configuration.

## Not tested
Real hosts, clusters, high availability, Ceph, Proxmox versions other than 9 (texts follow the 9.x documentation), and Tailscale against a real network.
