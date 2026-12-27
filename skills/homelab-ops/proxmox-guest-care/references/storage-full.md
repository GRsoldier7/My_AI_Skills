# A storage is filling up

Marks used here: **[PVE]** the Proxmox VE Administration Guide says it. **[ours]** our own rule or reasoning. **[not confirmed]** we could not find it in the maker's documentation. Details in [sources.md](sources.md).

## First: which kind of storage is it?

| Kind | What happens when it is full | How urgent |
|---|---|---|
| Holds guest disks | "If a storage runs full, all guests using volumes on that storage receive IO errors. This can cause file system inconsistencies and may corrupt your data." [PVE] | Highest |
| Thin pool (LVM-thin, thin ZFS volumes) | The volumes together can be "much larger than physically available space" [PVE], so it can fill while every guest still shows free space inside | Highest |
| Backup store | New backups fail. Guests keep running [ours] | High: no new backup tonight |
| Host's own disk | Host services and logs stop working [ours] | High |

A thin pool has two numbers: data and metadata. The guide shows both in the `lvs` output (`Data%`, `Meta%`) and says that when the data pool is extended, "the metadata pool must also be extended" [PVE]. What exactly happens when metadata fills is not in the guide; it points to `man lvmthin` [not confirmed]. Report both numbers when the readout has them.

## Looks that change nothing

Run one only when the pointer file lists it. Otherwise name it under "Not looked at".

| Look | Shows |
|---|---|
| `pvesm status` | Every storage: type, used, free, active or not |
| `pvesm list <storage>` with `--content` or `--vmid` | What lies on a storage: backups, guest disks, ISO images, templates |
| `pct df <vmid>` | How full a container is inside |
| `pct listsnapshot <vmid>`, `qm listsnapshot <vmid>` | Snapshots of one guest |
| `zpool status`, `zpool list`, `zfs list` | State and fill of ZFS pools |
| `lvs` | Fill of a thin pool, data and metadata |
| `pvesm prune-backups <storage> --dry-run` | Which backups the storage's keep rule would remove. "Only show what would be pruned, don't delete anything." [PVE] A backup job with its own keep rule prunes by that rule, not by this list [PVE] |
| `pct rescan --dryrun`, `qm disk rescan --dryrun` | Leftover disks, without writing them into a guest's settings [PVE] |

The last two rows delete or write when the flag is missing. Never type them by hand. Use them only as a fixed check that has the flag built in.

**These sound like looks and are not:** `pct fstrim` (writes to the guest's disks), `pct unlock`, `pct fsck`, `pct exec`, `pct enter`, `qm guest exec`, `pct push`, `pct mount`, `pct set`, `qm set`, any `pvesh` call other than `get`, any prune or rescan without its dry-run flag, `pvesm free`, any start, stop or reboot.

## What frees space, least risk first

Every row is a proposal for the owner. None is yours to do.

| # | Step | Frees | Risk | Way back |
|---|---|---|---|---|
| 1 | Wait for a running backup, restore or disk move to end, then read again | Its working space [ours] | None | Not needed |
| 2 | Trim: `pct fstrim <vmid>` for a container; inside a VM, the guest's own trim with the disk's discard option on | Space already deleted inside guests, returned to thin storage [PVE] | Low. Load on the disks while it runs | Not needed |
| 3 | Clean up inside one guest: old logs, package caches, old app data | What `pct df` shows as used | Depends on what is removed. The guest's owner picks | Only from a backup taken first |
| 4 | Remove snapshots nobody needs | The old data each snapshot still holds [ours] | The way back to that moment is gone | None |
| 5 | Prune backups by the keep rule already agreed | The backups beyond the rule | "You cannot recreate backups once they have been removed" [PVE] | None |
| 6 | Remove ISO images and container templates no guest uses | Their size | Low if they can be downloaded again | Download again |
| 7 | Remove unused disks and leftover volumes | Their size | Highest. May be the only copy of someone's data | None |
| 8 | Move a guest disk to another storage, or grow the storage | Room on the full one | A move keeps the original as an unused volume by default [PVE], so nothing is freed until that original is removed (step 7) | Move back |
| 9 | Buy or add drives | New room | Money and a change to the host | Owner's call |

Notes that change the ranking:

- Step 5: show the dry-run list first, and say that it follows the storage's rule. When a job has its own keep rule, report both rules. Backups marked protected are skipped by pruning [PVE]. The keep rule counts per guest type and ID: if an ID was used again for a new guest, the old guest's backups are pruned together with the new one's [PVE]. Say so when an ID in the list was reused.
- Step 7: before any volume of an ID is proposed for removal, list everything with that ID (`pvesm list <storage> --vmid <vmid>`). Volumes "can also be volumes of an earlier guest" [PVE].
- Steps 4 and 7, and any removal of a whole guest: the option opens with that guest's newest backup (date, where it lies, tested or not), before the removal is named. An old or untested backup, or one on the same disks as the guest, is a risk to state and not a comfort. Then the option starts with a fresh backup to the backup store, and the removal waits for it [ours].
- Step 2 only helps on thin storage [ours], and for a VM only when its disk has the discard option [PVE]. The guide calls regular trimming good practice in its Ceph chapter [PVE].
- One yes per guest and per snapshot. "Trim the three largest" is three calls, or one call that names all three and says so.

## Never without the owner's yes for that one item

- Any backup, protected or not.
- Any guest disk, unused disk, or volume of an ID that no longer has a guest.
- Any snapshot.
- Any guest.
- Anything in a host folder that is mounted into a container.
- Any file removed by hand inside a backup folder. Protection is kept by Proxmox, not by the file system [PVE]: a hand removal goes around it.

## Never as a way to make room

- Lowering a keep rule.
- Switching a backup job off or leaving a guest out of it.
- Removing a protection mark.
- Unlocking a guest. A lock is safe to remove only when the action that set it is no longer running [PVE].

## How to bring it

1. Name the storage, its kind, its fill and what lies on it by size, largest first.
2. Say how fast it grew if two readouts exist. With one readout, say "growth not known".
3. Offer the lowest-numbered steps that would bring it under the watch line. State how much each frees only when the readout shows it; otherwise write "amount not known until looked at". A disk's size in the readout is the most it could hold, not what its removal frees on a thin pool.
4. At 95% or more on a guest-disk storage or thin pool, do not wait for the next report. Bring the call now, also from a stale readout, marked stale [ours].
