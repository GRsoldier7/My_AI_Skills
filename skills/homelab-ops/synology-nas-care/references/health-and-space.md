# Pool, volume and drive health, and a volume that fills up

Marks: **[SYN]** = Synology Knowledge Center, DSM 7 pages read on Dec 18, 2026. **[ours]** = our own working rule. **[not confirmed]** = looked for in Synology's pages and not found. **[Linux]** = general Linux knowledge, not from Synology. Page list: [sources.md](sources.md).

## Three layers, one above the other

| Layer | What it is | Where the owner reads it in DSM |
|---|---|---|
| Drives | The disks | Storage Manager > HDD/SSD |
| Storage pool | Drives joined into one group. Only some types survive a drive failure: read which type this pool is | Storage Manager > Storage |
| Volume | The file system on the pool; shared folders live here | Storage Manager > Storage > Volume |

Storage Manager > Overview sums it up in one word [SYN]:

- **Healthy**: "All storage pools and volumes are normal and working properly."
- **Warning**: "Your data are still safe but we highly recommend paying attention to the potential issues and take corresponding actions as soon as possible."
- **Critical**: "Severe issues have occurred and may result in data loss. Please take corresponding actions immediately."

## Storage pool words

| Word | What Synology says [SYN] | What you do |
|---|---|---|
| Healthy | Normal | Nothing. One line under "Fine" |
| Degraded | "one or more of its drives becomes defective, but the storage pool remains accessible because no data loss has occurred" | First call, today. The pool has less protection left for the next fault, often none [ours]. The repair is the owner's: replace the drive, then Repair. "The Repair option only appears when a storage pool is degraded." |
| Crashed | "you can no longer repair it by yourself" | First call, now. Propose no clean-up, no restart and no repair attempt. The owner decides between restoring from backup and Synology support |
| Missing | "no drives can be detected" | Same as crashed: the owner's call |
| Running data scrubbing | A scheduled check is running; it changes back to Healthy when done | Nothing. Mention it |

A degraded pool is also "temporarily removed from data scrubbing schedules" [SYN]. A repair puts hours of load on the remaining drives [ours], so before the owner starts one, ask whether the newest backup is fresh.

Synology gives no single table of every pool and volume status for DSM 7 [not confirmed]. If the readout shows a word that is not in this file, report it as written and say you do not know it.

**A readout made over the shell uses Linux words, not DSM words.** In the Linux drive-group list, `[UU]` means every member is up and `[U_]` means one is missing, which DSM shows as Degraded [Linux]. Synology's help pages document the DSM screens only, so when the two disagree or you are unsure, ask the owner to read Storage Manager.

## Drive words

From the DSM 7 HDD/SSD help page [SYN]:

- **Healthy**: "This drive is in good condition, or its warning has been suppressed or disabled." Note the second half: a silenced warning also reads as healthy.
- **Critical**: critical errors, read-only mode, or an SSD at the end of its life. "We recommend replacing the drive immediately."

From a Synology article whose stated scope is DSM 6.2 to 7.1.1 (newer versions may word it differently) [SYN]:

- **Warning**: "The system has detected issues or an increase in bad sectors on the drive." Keep watching the count.
- **Failing**: "The system has detected severe issues on the drive. Drive integrity may not be guaranteed."
- **Access Error**: the drive dropped out or cannot be read or written.
- "A drive is likely defective and needs replacement if it has entered Warning, Critical, or any other abnormal statuses."

Bad sectors [SYN]: "It is only a cause for concern if there is a sharp increase in the bad sector count, which may indicate that the drive is failing." So compare with the last readout before you raise a call. One number alone says little.

Health tests [SYN]:

- Quick and Extended S.M.A.R.T. tests, by hand or on a schedule (Storage Manager > HDD/SSD > Settings > Test Scheduler).
- Extended test: "Recommended to be executed at least once a month for more accurate results."
- "An NVMe SSD has its own monitoring mechanism. It does not support the S.M.A.R.T. test or bad sector warning."
- "System performance may be affected temporarily during the test." Starting a test is a change in load: the owner's yes.

If the readout has no drive health, write the fixed line: "Not looked at: drive health. You can read it in Storage Manager > HDD/SSD." Never write "drives fine" because nothing complained.

## Data scrubbing

[SYN] "Data scrubbing is a data maintenance feature that amends data in storage pools that are incorrect or incomplete. We recommend performing data scrubbing periodically". Synology's example: "once every three months and during off-peak hours."

- Only on Btrfs volumes, or on pools of type SHR with three or more drives, RAID 5, RAID 6 or RAID F1 [SYN]. On other setups, say it does not apply.
- Without "data checksum for advanced data integrity" on a shared folder, a scrub cannot check or repair that folder's data [SYN]. The setting shows at Control Panel > Shared Folder > Edit > Advanced. Report which folders lack it. Whether it can be switched on later for an existing folder is not stated in the pages read [not confirmed], so propose no rebuild of a folder to get it.
- Look: is a schedule set, and when did the last one finish? No schedule is an upkeep call (rank 7), not an emergency.

## A volume that fills up

What Synology says [SYN]:

- "We recommend keeping the volume usage below 80% to prevent performance issues and potential errors with packages or services."
- "If the volume becomes full, it could cause performance issues or unexpected errors."
- A Btrfs volume reserves up to 4% for its own bookkeeping. If that runs out, "you will no longer be able to perform operations associated with metadata, such as writing or modifying files and packages", even when free space still shows.
- "A minimum of 100 MB of free space is required to create a shared folder snapshot."
- A low capacity warning can be set per volume: Storage Manager > Storage > the volume's menu > Settings > Low capacity notification. Its default numbers are not in the pages read [not confirmed].

Whether a full Btrfs volume turns read-only is not stated in Synology's pages [not confirmed]. Do not claim it.

What you do:

1. Report the volume's percent and free amount from the readout, and how it moved since the last readout if you have one.
2. Find where the space is before proposing anything: [space-snapshots-recycle.md](space-snapshots-recycle.md).
3. Check that a low capacity warning is set and reaches a person (below).
4. Options to offer, least risk first: wait for background clean-up after an earlier delete; the owner empties recycle bins; the owner's clean-up lifecycle; the owner expands the volume or pool or adds drives (that one spends money).

## Does a warning reach a person?

A NAS that warns into an unread screen warns nobody [ours]. From Synology [SYN]:

- Mail is set at Control Panel > Notification > Email, with a "Send Test Email" button.
- Rules decide which events are sent: All, Warning (warning and critical), Critical.
- Events named in the help pages include a volume running out of space and failed backup or restore tasks. The full event list is inside DSM, not in the pages read [not confirmed].

Check, or ask: is mail set up, which rule is active, and did a test mail ever arrive? Sending a test mail is an action: propose it.

## DSM updates

[SYN] "You can only update to a newer version. Updates are irreversible." Before one: "Your drives should be in a Healthy status", and "we strongly recommend creating a backup before you start". Important (security) updates can install by themselves if the owner set that.

So an update proposal always carries: drive and pool status, backup age, the release notes read, and a quiet time. On a NAS in Warning, an update is not proposed as routine: bring it as a call with the Warning named, so a security update is not silently left out [ours].
