# Guest upkeep: updates, reboots, snapshots, container risk

Marks: **[PVE]** Proxmox VE Administration Guide. **[wiki, old]** Proxmox wiki page last edited in 2021. **[ours]** our own rule. **[not confirmed]** not found in the maker's documentation. Details in [sources.md](sources.md).

## Updates on the host

- The maker's way: `apt update`, then `apt full-upgrade`, or the Updates panel of the node [PVE].
- Plain `apt upgrade` "may result in a partially upgraded or broken package state" [PVE]. If a proposal or a script uses it on the host, flag it.
- Continue only "if apt update did not hit any error" [PVE].
- Proxmox checks for updates every day and mails the root user [PVE]. If that mail reaches nobody, the owner never hears about updates: check where it goes (see [drive-health.md](drive-health.md), "Does the warning reach a person?").
- Minor version steps are normal updates, but "you should still check the release notes" [PVE].

What you report: how many updates wait and since when, and whether a kernel is among them. What you propose: a time window, a backup of the host's settings and of the most important guests first, then the update through `homelab-safe-change`.

## Reboots

- A new kernel runs only after the host restarts. The guide says so only indirectly: security checks are right only when the host "has at least been rebooted since the last kernel update" [PVE]. A general "restart after every kernel update" rule is not in the guide [not confirmed]; we treat a host that runs an older kernel than the newest installed one as owing a restart [ours].
- "Containers use the host kernel directly" [PVE]. So restarting a container never loads a new kernel, and a host restart stops every guest on it.
- Restarting a container applies its pending setting changes [PVE]. Before proposing a restart, read whether changes are pending, only through the fixed pointer-file check that leaves out secret lines (see SKILL.md), so that the restart does not switch on something nobody expects. Without that check, say that pending changes were not looked at.
- Start-at-boot, start order and start delay decide what comes back after a host restart, and in which order [PVE]. A guest that matters and has start-at-boot off stays down: report it.
- A container shutdown waits 60 seconds by default before it gives up [PVE]. A guest that needs longer to stop cleanly needs a longer timeout.

A host restart is downtime for everything. Bring it as a call with: which guests go down, for how long, which come back by themselves, which do not, and when the owner wants it.

## Updates inside a container

This section is what you propose. You never run anything inside a guest: `pct exec` and `pct enter` are changes, not looks. The guide does not describe how to update the system inside a container [not confirmed]. It is the guest's own package tool, run inside the guest (`pct exec` or `pct enter` reach it [PVE]). What the proposal holds [ours]:

1. A snapshot or a backup of that container first (next section).
2. One container per call, the least important first. "Yes, update the containers" is a yes to the first one only.
3. After the update: does the service answer? Only then the call for the next one.
4. A container whose system is past its end of support is a finding on its own: updates no longer fix it.

`pveam update` only refreshes the list of templates. It updates no container [PVE].

## Snapshot or backup before any change

- A snapshot is the quick way back. It is possible only when every disk of the guest lies on storage that supports it. The guide's storage table has a Snapshots column: read the storage's type there. ZFS, LVM-thin, Btrfs (a technology preview), Ceph RBD and qcow2 disk files on file storage have it; for VMs, since Proxmox VE 9, so do plain LVM and some network block storage, as a chain of volumes [PVE]. Do not tell the owner "no snapshot possible" from memory. "NFS does not support snapshots" by itself [PVE].
- Host folders mounted into a container are outside the storage system, "so you cannot make snapshots or deal with quotas from inside the container" [PVE]. Whether a snapshot of such a container is refused or only leaves the folder out is not in the guide [not confirmed]. Either way the folder's files are not in the snapshot.
- A VM snapshot can include memory. Without it, the guest agent freezes the file systems so the disks are consistent [PVE].
- A snapshot sits on the same disks as the guest. It does not survive the loss of that storage [ours]. For a change that could damage the storage itself, or when no snapshot is possible, take a backup instead.
- Snapshots left behind hold space and are easy to forget. Older than 14 days: ask whether it is still wanted [ours].

The check for "can this guest be snapshotted" and the hand backup belong to `homelab-safe-change`.

## Privileged or unprivileged: what it means for risk

| | Unprivileged | Privileged |
|---|---|---|
| Who is root inside | A user without rights on the host: root inside is "mapped to an unprivileged user outside" [PVE] | Root on the host, held back by AppArmor, seccomp and namespaces [PVE] |
| The maker's view | The LXC team says unprivileged containers are safe by design [PVE]. | The LXC team regards privileged containers as unsafe, will not treat new escapes as security issues worth a quick fix, and says they belong only in trusted settings [PVE]. |
| Default | Yes, for new containers [PVE] | Only when chosen |
| Host folders | Permission problems from the user mapping [PVE]; files can show wrong owners [wiki, old] | Work without mapping |

How to rank a privileged container [ours]:

1. Reachable from outside the home network, or runs software that takes input from strangers: high. A break-in there is one step from the host.
2. Has host folders mounted, above all wide ones: high. The wiki says never to bind-mount system folders such as /, /var or /etc into a container [PVE].
3. Has AppArmor switched off (`lxc.apparmor.profile = unconfined`): high. The guide calls that not recommended [PVE].
4. Internal only, no host folders, a trusted service: note it, no call.

The admin guide says full virtual machines generally isolate better [PVE]. For a service that faces strangers, a VM or an unprivileged container is the safer home.

Other settings worth a line in the report:

- `nesting` is "best used with unprivileged containers" [PVE]. On a privileged one it widens what a break-in can do [ours].
- `keyctl` is for unprivileged containers and is needed by some software such as Docker [PVE].

Changing a container from privileged to unprivileged: the guide has no procedure and says the setting "should not be modified manually" [PVE]. An old wiki page describes doing it through a backup and a restore with the unprivileged option [wiki, old]. Treat that as a project with its own test restore, never as a quick switch. File owners inside change; host folders need new permissions.

## Locks

A guest shows a lock while a backup, snapshot or migration runs [PVE]. The lock setting also has a value for trim, so we expect one during a trim too [ours]. A lock that stays after the task ended blocks the next backup. Unlock is a change, and the docs advise it only when the task that set the lock is known to have stopped [PVE]. Report the lock, its kind and since when. Propose the unlock only with proof that no task and no backup is running.
