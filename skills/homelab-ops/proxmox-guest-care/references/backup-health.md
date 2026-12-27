# Backup health and the test restore

Marks: **[PVE]** Proxmox VE Administration Guide. **[PBS]** Proxmox Backup Server documentation. **[API]** Proxmox VE API reference. **[ours]** our own rule. **[not confirmed]** not found in the maker's documentation. Details in [sources.md](sources.md).

## Ten questions per guest

Answer each from the readout. An unanswered question is "not looked at".

| # | Question | What counts as trouble | Fact behind it |
|---|---|---|---|
| 1 | Is there a backup at all? | None | |
| 2 | How old is the newest one? | Older than two of its scheduled runs; 7 days when the schedule is unknown [ours] | |
| 3 | Is the guest in a backup job? | In no job. The API has a list for this: `/cluster/backup-info/not-backed-up`, "Shows all guests which are not covered by any backup job." [API] | A guest made after the job was set up is easy to miss |
| 4 | Did the last run succeed? | Failed, or no run at the scheduled time | A run that was due while the host was off is skipped unless the job has `repeat-missed` [PVE] |
| 5 | What does the backup leave out? | Data on a volume the backup skips | See "What a backup leaves out" |
| 6 | Where does the backup lie? | On the same disks as the guest. Or only inside the same machine: another drive in the host covers one failed drive, not the loss of the host [ours] | The guide recommends Proxmox Backup Server "on a dedicated host" [PVE] |
| 7 | How many are kept? | One. One bad file then means none [ours] | See "Keep rules" |
| 8 | Is the newest one a plausible size? | Much smaller than the one before, or zero [ours] | |
| 9 | Would anyone hear about a failure? | No notification target that reaches a person | "Backup failed" is a notification event [PVE]. Sending errors go to the system journal, not to the task log [PVE] |
| 10 | Was a backup of this guest ever restored as a test? | Never, or more than 90 days ago [ours] | See "Why only a restore proves a backup" |

## What a backup leaves out

- Container: "By default additional mount points besides the Root Disk mount point are not included in backups." A volume mount point is included only with `backup=1` [PVE].
- Container: "Device and bind mounts are never backed up." After a restore, only their settings come back, not their files [PVE]. Data in a host folder mounted into a container needs its own backup. Find out where that is, or report that there is none.
- VM: a disk can be set to "No backup" [PVE].
- Per job, the API lists which volumes are in and which are out: `/cluster/backup/{id}/included_volumes` [API].

A guest whose important data sits on a skipped volume has no usable backup, however fresh its backup file is. Rank it as finding 3.

## Keep rules

- The rule is `prune-backups` with `keep-last`, `keep-hourly`, `keep-daily`, `keep-weekly`, `keep-monthly`, `keep-yearly`, or `keep-all` [PVE].
- A rule on the job wins over the rule on the storage [PVE].
- Protected backups are skipped by pruning and do not count toward the rule [PVE].
- Backups are grouped by guest type and ID. A new guest that reuses the ID of a removed one shares its group, so pruning treats old and new as one history [PVE].
- "You cannot recreate backups once they have been removed" [PVE]. Report a keep rule. Never propose lowering one to make room.

## Why only a restore proves a backup

A backup file that exists shows that a job ran. It does not show that the guest comes back.

- "Therefore, ensure that you perform regular backups and run restore tests." [PBS, Introduction]
- "It is recommended to frequently test restoring and booting backups. Make sure to restore to a new guest and not to overwrite your current guest." [PBS, Storage]
- Verification jobs on Proxmox Backup Server are "an additional, but not a sufficient protection measure" [PBS].

The second and third quotes stand in that documentation's passage on ransomware protection. We apply them to backups in general [ours].

The Proxmox VE guide itself has no sentence telling you to test restores [not confirmed there]. The statements above come from the same maker's backup server documentation and are about restoring guests.

A restore test answers what nothing else can: the file reads to the end, the guest starts, its service answers, its data is as new as the backup claims.

## Test restore to a spare ID: the plan you prepare

You prepare this. The plan has five restore steps, numbered so they are never mistaken for the option letters of a report. Each step is its own call and needs its own yes. A yes to "the test restore" as a report option is a yes to restore step 1 only. The removal in step 4 is never bundled with another step. `homelab-safe-change` carries each one out and holds the exact commands.

Before proposing:

1. Pick the guest: the most important one never tested, or the one tested longest ago.
2. Pick the newest backup of it and note its size.
3. Check room: the target storage needs at least the guest's full disk size free, and must stay under the watch line afterwards [ours]. If not, the test itself is a storage risk: say so and stop.
4. Take a spare ID from the range in the pointer file. The API can confirm that an ID is free: `/cluster/nextid` [API].
5. Read which host folders, devices and network settings the backup's settings name, only through the fixed pointer-file check that leaves out secret lines (see SKILL.md). Without that check: "not looked at", and restore step 2 then covers every mount, device and network card the copy turns out to have.

The proposal:

| Restore step | What happens | Why this way | Risk |
|---|---|---|---|
| 1 | Restore the backup to the spare ID with `--unique 1`, not started | A new guest, never over the original [PBS]. `--unique` gives it a new network hardware address and its own guest identity [PVE]. Start is off unless asked [PVE] | Load on the disks while it runs. A speed limit (`--bwlimit`) keeps other guests responsive [PVE]. Until step 2 is done the copy still has the original's address, host folders and start-at-boot setting: a host restart or a "start all" in that window starts a second guest on the original's data [ours] |
| 2 | Straight after step 1, agreed with the owner in advance so the copy does not wait: before the first start, take away host folder mounts, passed-through devices and hook scripts from the copy; set every network card to link down; set start-at-boot off; check that no backup job picks the copy up | The copy has the original's address and the original's host folders. Started as is, it would clash with the original on the network and write into the original's data [ours] | A missed mount means two guests write to one folder |
| 3 | Start the copy. Check that it boots, the service runs, and the newest record in its data is as new as the backup | This is the proof | The copy uses memory and CPU while it runs |
| 4 | Stop and remove the copy, after listing every volume with that ID | Frees the room. With `--destroy-unreferenced-disks 1` the removal also takes other volumes of that ID, which "can also be volumes of an earlier guest" [PVE] | Removing the wrong ID. Read the ID back to the owner |
| 5 | Record: date, guest, which backup, time taken, what was checked, result | The next check reads this record | None |

Rules for the plan:

- Never `--force`. It overwrites an existing guest [PVE].
- Since Proxmox VE 9.3 a restore over a guest with a different identity is refused unless `allow-identity-mismatch` is set [PVE]. A test never needs that option. If someone proposes it, stop and ask why.
- A VM follows the same plan with `qmrestore` [PVE].
- Data in host folders is not in the backup, so the copy starts without it. If the service cannot start without that data, say that this backup alone cannot bring the service back, and rank that as finding 3.
- If a restore fails half way: check that no task is still running before any unlock, and list the volumes of that ID before any removal [PVE]. Each is its own step for the owner.

## How to bring it

One row per guest, worst first:

```
Guest | Newest backup | In a job | Last run | Left out | Kept | Last test restore | Verdict
```

Verdict is one of: covered and proven; covered, never proven; partly covered (name what is left out); not covered. In a phone report the table becomes lines: the guests that are not covered or partly covered by name, the rest as a count under "Fine". Then one call per "not covered", and one call for the test restore you suggest next. When that makes more than five calls, the guests beyond the fifth are listed by name as "also without a usable backup", never as lower priority.

After the table, one line on place: do all backups lie inside the same machine as the guests, and does the readout show any copy outside it? A second drive in the host is worth saying, and it is not an off-host copy. With no copy outside the host, say so plainly. Do not file it under "Fine" [ours].
