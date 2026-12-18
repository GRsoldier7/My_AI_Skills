---
name: homelab-safe-change
description: "Use before changing anything on a Proxmox host, LXC container, VM or tailnet: restart, resize, new limit or mount, package or Docker image upgrade, restore, unlock, storage clean-up, Tailscale policy, tags or serve. Checks that a way back exists, takes one approved change at a time, proves the result and keeps the undo ready. Use homelab-access-diagnosis first when the cause is not known yet. Not for code releases from a repository."
metadata:
  version: "1.0.0"
  domain-category: homelab
  last-reviewed: "2026-12-16"
---
# Home-Lab Safe Change

One change, with a way back that was checked before, and proof after. If there is no way back, the right result is a clear "no, not like this".

## 1. Gate: all five, or stop

1. **Cause.** You know why this change fixes the problem, or the owner asked for the change itself. Otherwise go back to homelab-access-diagnosis.
2. **Earlier decision.** Look for a decision record on this service (homelab-decision-record). Do not overturn one in silence.
3. **Way back.** For a container, run this on the Proxmox host (read-only, it runs none of the commands it proposes):
   ```
   bash scripts/undo-check.sh CTID [--storage BACKUP_STORAGE]
   ```
   Exit 1 is a stop, not a hint. Exit 3 means unknown: close the gap first. Exit 0 says that a way back can be made, not that it exists: make it, and read what it does not cover.
   The script knows containers only. For a VM or the host go through the hand check in [proxmox-changes](references/proxmox-changes.md). For the tailnet the way back is a saved copy of the old policy or setting. Where no way back was checked, stop.
4. **Own line.** The change must not cut the path you work through. For network, SSH, firewall or Tailscale changes a second way in has to be open and tested first. Plan a timed undo on the machine that is changed. It is part of the yes in point 5; start it only after that yes, right before the change: `systemd-run --on-active=5m --unit=undo-net /bin/sh /root/undo-net.sh`. The script holds the whole undo (put the saved file back, then reload) with full paths; check it with `sh -n`. Put no `&&` behind the command: your own shell would run that part at once. Check with `systemctl list-timers undo-net.timer`. After the change open a NEW connection over the changed path, and only then run `systemctl stop undo-net.timer`. A reboot removes the timer. Run `sshd -t` before SSH is reloaded. Never stop or restart the guest that you run in.
5. **Yes.** The owner said yes to this exact command, after seeing it. A yes for one step does not cover the next.

Ask like this:

```
Change: [what, on which guest, why]
Command: [exact]
Interrupts: [what stops, how long, who notices]
Before: [snapshot or backup command]
Undo: [exact command]   Does not cover: [from undo-check]
Success is: [the check, with the value expected]
```

## 2. Do

1. Record the "before" of the check that has to improve. The same check, run the same way, comes after.
2. Make the way back, and wait for it. A Proxmox job is finished when its task is `stopped` and its result is exactly `OK`. The command coming back is not proof. "WARNINGS" needs reading.
3. Run one command. Not a chain, not "and while I am here".
4. Anything unexpected: stop. Do not stack a second change on a first that you do not understand. Undo, or report and wait.

Long jobs over SSH: start them so that a lost connection does not kill them, for example with `systemd-run --unit=<name> <command>`, and follow the unit.

## 3. Prove

- The original symptom is gone, with the same check as before.
- The neighbours are fine: other guests on the host, the service from where users sit, the next backup job.
- It survives a restart, if it has to. `pct pending CTID | awk '$1=="new"||$1=="del"{print $1,$2}'` prints nothing.
- Watch for as long as the problem needed to appear. A leak that took two days is not fixed after two minutes: say when you will look again.

Three failed tries: stop, undo to the last good state, and question the design with the owner.

## 4. Close

```
Changed: [what, when]   Result: [before -> after]
Undo: [command], good until [snapshot removal date]
Left over: [snapshot to delete, backup to unprotect, follow-up check]
```

Remove the snapshot once the change has proved itself; that is a delete and needs its own yes or was part of the first one. Write a decision record when a limit, threshold, schedule, route or access path changed.

## Details

- Containers, disks, backups, restores, locks: [references/proxmox-changes.md](references/proxmox-changes.md)
- Package, Docker and app upgrades, limits: [references/service-upgrades.md](references/service-upgrades.md)
- Tailscale policy, tags, serve: [references/tailscale-changes.md](references/tailscale-changes.md)

## Guardrails

- Never on a guess: `pct unlock`, `pct destroy`, `pct restore --force`, `zpool` or `lvremove` commands, `docker volume rm`, `docker system prune --volumes`, deleting backups.
- A snapshot is not a backup. It sits on the same disks.
- Never a hand-made `vzdump` without `--prune-backups keep-all=1`: it can delete older backups.
- No secrets in commands, notes, task descriptions or records. Never the bare `pct config`, `qm config`, `pct pending` or `pvesm extractconfig`: they print `env` values, often passwords. Ask for single keys, as in the references.
- Never weaken a fence to get a job done: no privileged container, no `chmod 777`, no "allow all" rule, no host key check turned off.

_Prior art, rewritten in our own words: see CREDITS.md._
