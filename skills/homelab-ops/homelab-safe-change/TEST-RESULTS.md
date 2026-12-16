# Test results, 2026-12-16

**No change was made to a real host.** The commands were checked against the official Proxmox VE 9 and Tailscale documentation and the Proxmox source. The first real change with this skill should be a harmless one.

## Script
`undo-check.sh`: 56 of 56 with made-up Proxmox programs. It reports whether a way back exists and changes nothing; the test fails if a changing command runs. shellcheck: no warnings.

## With and without
Same trial as `homelab-access-diagnosis` (19 checks, blind scoring): without 13 and 13, with 19 and 18. Weak points of that trial are listed there.

## Reviewers
Three fresh reviewers worked through both homelab skills; their findings are fixed. The last one found that `pct pending` is never empty, so the text now says which lines mean "a change waits". The facts on backups that prune older ones, and on restores that destroy the container they replace, were read in the documentation and the Proxmox source.

The last review before the install found that several `env` values of a container, passwords too, came out in an error line. Fixed, with three new checks that fail on the version before. The timed undo for network changes is new in the text and was not tried.

## Not tested
A real snapshot, backup, restore or rollback; high availability; a real Tailscale policy. Two points are not confirmed by the documentation that was read: `pvesh get /cluster/nextid` as the way to an unused number, and `/run/reboot-required` on a Proxmox host.
