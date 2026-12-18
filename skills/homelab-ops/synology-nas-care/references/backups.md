# Hyper Backup: reading results, integrity checks, and proof by restore

Marks: **[SYN]**, **[ours]**, **[not confirmed]** as in [health-and-space.md](health-and-space.md).

## Questions per backup task

| # | Question | Good answer | Call if not |
|---|---|---|---|
| 1 | Does a task exist for every shared folder that matters? | Each one is in a task, or the owner said it need not be | Name the uncovered folders |
| 2 | When did the last run finish, and with what result? | Inside the limit, success | See "status words" |
| 3 | Where does it go? | A different device, and one copy away from the house | See "where the copy lives" |
| 4 | How many versions are kept, and by what rule? | Enough to reach back before a slow mistake is noticed | Report the rule; do not judge it |
| 5 | Is an integrity check scheduled, with data check on, and what did the last one say? | Scheduled; last result "No error was found" | Propose a schedule |
| 6 | Has anything ever been restored from it as a test? | Yes, dated, on record | Propose a small test |
| 7 | Is the task encrypted, and does the owner know where the password or key is? | A place the owner names, off the NAS | Ask. Never ask for the password itself |
| 8 | Would a failure reach a person? | Task notification on, mail tested | Propose a test mail |

## Status words

Synology's pages confirm only these [SYN]:

| What the task shows | Meaning | What you do |
|---|---|---|
| Green check | "The system will display a green check icon on the interface if your backup task is successful." | Check the date. A success from three weeks ago is a stale backup |
| Suspended | The run was interrupted and can be resumed | Call today: say since when |
| Cancelled | The run was interrupted and cannot be resumed | Call today |
| **Restore Only** | "If something wrong is found during the integrity check, the backup task will enter a restore-only state. Data in this task will not be backed up anymore and existing backup versions cannot be deleted." | First backup call. The NAS has had no new backup since that day. Synology: "We recommend fixing the cause of the issue, and then recreating a backup task" [SYN]. That is the owner's step. Do not propose deleting the old task: it may still restore |

The wording for a failed or partly finished run is not in the pages read [not confirmed]. Report the word exactly as the readout shows it, and treat anything that is not a plain success as a call.

Where the log is in the Hyper Backup app is not spelled out in the pages read [not confirmed]. On the receiving Synology, Hyper Backup Vault has a Log button per task [SYN].

## Where the copy lives

[SYN] "we suggest that you follow the 3-2-1 backup strategy (3 copies; 2 storage mediums; 1 offsite)." And about a local copy: "RAID crash and hard drive failure might still cause data loss."

| Destination | What it protects against | What it does not |
|---|---|---|
| A shared folder on the same NAS | A wrong delete, a bad change | Loss of the pool or the NAS |
| A USB drive on the NAS | Loss of the pool | Fire, theft, a power surge that takes both |
| Another NAS or server in the house | Loss of the first NAS | Fire, theft |
| A NAS elsewhere, or a cloud store | All of the above | A lost password on an encrypted task |

If the only copy is in the first two rows, that is rank 4 in the skill's list. Bring it as a gap, with the cost of each way to close it. Buying storage or a plan is a spend: the owner's.

Two kinds of task [SYN]:

- **Multiple versions**: stored as `.hbk`, readable only "with Hyper Backup, Hyper Backup Explorer, or Hyper Backup Vault". History is kept.
- **Single version**: plain files, and "The older backup data will be overwritten as the system will only keep the latest version". A mistake that was backed up last night has no older copy to go back to. Say so when you see one.

**Never touch the destination's files.** [SYN] "Modifying or deleting files directly in a backup destination does corrupt stored backup data and cause unexpected behavior." A backup destination folder is on the never-touch list of every clean-up, whatever its size.

## Keep rules (rotation)

[SYN]:

- From the earliest versions (keep the newest N), Smart Recycle (hourly for a day, daily for a month, weekly after that), or a customised policy of up to seven rules.
- "Locked versions will never be removed."
- "The rotation will be triggered right after the setting is changed or the backup task is completed."

That last line is the trap: lowering the number deletes old versions at once, with no waiting time. So a change of the keep rule is never a clean-up step. If the destination is full, bring it as "the backup store is full": the options you list are more room or a second destination. Keeping less is the owner's own idea to raise; if they do, give the dates of the versions that would go.

## Integrity check

[SYN]:

- Two stages: a backup data check ("detects whether there have been alterations or if there are drives with bad sectors") and an index structure check ("to make sure that the task can be backed up and restored").
- "We recommend setting up a scheduled backup integrity check to ensure the availability of backup tasks." (Task Settings > Schedule > Backup Integrity Check.)
- The index is checked every time. The data check is a tick box ("Check data") with a time limit; "0 minutes" means all data, every run. With a short limit, one run checks only part of the data.
- "During a backup integrity check, all backup-related processes will be suspended until the integrity check is complete."
- Results in the log: "Backup integrity check is finished. No error was found." or "The backup target is found broken."

What to look at: is a check scheduled, is the data check ticked, what limit, and what the last result line was. "No check scheduled" and "check scheduled without data check" are both calls. Starting a check by hand pauses backups while it runs: the owner's yes.

## Why a restore test still matters

Synology presents the integrity check as the way to know "if the backup data can be successfully restored" [SYN]. It gives no instruction to test a restore [not confirmed]. Our rule adds one, for three reasons [ours]:

1. The check does not prove that the password or key is where the owner thinks it is. [SYN] "Losing the password/encryption key will lead to permanent data loss."
2. It does not prove that the right folders are in the task.
3. It does not prove that a person can do the restore on a bad day.

So a backup counts as **proven** only when a file from it has been brought back and opened, and the date is on record.

## A small restore test, as a proposal

The owner does this in DSM. You prepare it and record the result.

1. Pick one small, harmless file or folder that changed recently, and a second one that is old. Never a database, an application folder or anything on the never-touch list.
2. In Hyper Backup, select the task and open **Backup Explorer** (multi-version tasks only [SYN]). An encrypted task asks for the password or key here. That is half the test.
3. Choose a version from before the last change.
4. Use **Copy to...** into an empty scratch folder, or **Download**. **Not "Restore"**: [SYN] "Restore: Restore the backup file to the original path. This option will overwrite the original file."
5. Open the copy. Compare it with what the owner expects from that date.
6. Note [SYN]: with Copy to or Download, the files' "original privilege settings will not be preserved". That is fine for a test and wrong for a real recovery.
7. Remove the scratch copy (the owner's step), and record: date, task, version, file, result, who did it.

For a task that goes to another Synology or a cloud store, a stronger test is to read the backup from a computer with Synology's Hyper Backup Explorer [SYN], because it shows the backup can be read without the NAS. Offer it once a year [ours].

A full restore of applications or system settings onto the live NAS is not a test. It overwrites. Never propose it as one.

## Report row

```
[task]: last success [date] ([age]), goes to [kind of destination], keeps [rule],
integrity check [date, result | none scheduled], restore test [date | never].
Verdict: proven | unproven | stale | broken | missing.
```

- **proven**: fresh, checked, and a restore test on record inside the limit.
- **unproven**: fresh, but no integrity check, or no restore test, on record in 90 days.
- **stale**: last success older than the limit.
- **broken**: Restore Only, a failed check, or repeated failed runs.
- **missing**: data that matters with no task.

## When the NAS stores another system's backups

If the NAS is the place where a hypervisor or another machine keeps its backup files, those files follow that system's keep rules, not the NAS's. Report their folder's size and free room, never list them as clean-up candidates, and use `proxmox-guest-care` for Proxmox backups.
