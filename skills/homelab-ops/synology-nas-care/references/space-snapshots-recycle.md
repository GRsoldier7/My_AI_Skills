# Where the space is: snapshots, recycle bins and why a delete frees nothing at first

Marks as in [health-and-space.md](health-and-space.md): **[SYN]**, **[ours]**, **[not confirmed]**.

## The one thing to remember

On a Synology NAS a deleted file can still be held in three places, and the space comes back only when all three let go [SYN]:

1. **The recycle bin** of its shared folder. "Files that are not permanently deleted continue to consume storage space."
2. **Snapshots** taken while the file existed. "Data in the recycle bin is also protected by snapshots."
3. **Background clean-up** on Btrfs. "When data is deleted from a Btrfs volume, the system relies on a background task to reclaim storage."

Synology's own summary: "If you delete snapshots and find less released space than expected, it could be due to ongoing space reclamation or the space still being used by other snapshots, recycle bins, or file clones."

So never tell the owner "deleting this frees N GB". Say: "up to N GB, after the recycle bin is emptied and the snapshots from before [date] have expired."

## Snapshots

What they are [SYN]:

- "A point-in-time copy stored in the same volume with minimal additional usage". Same volume: when the volume or the NAS is lost, the snapshots go with it.
- For shared folders (and LUNs) on Btrfs volumes only.
- They keep "only changed files or data blocks". A fresh snapshot costs almost nothing. It starts to cost space when files it remembers are changed or deleted: "Deleting data that has been taken snapshots will affect the snapshot size."
- When made visible, they show up as a `#snapshot` folder inside the shared folder. Nobody can write there.
- "Backing up snapshots to other storage devices is not supported". They can be replicated to another volume or another Synology NAS.

How long they stay [SYN]:

- A retention policy per shared folder: keep the latest N, keep all for N days, or a smart policy (hourly, daily, weekly, monthly, yearly).
- **Locked** snapshots are skipped by the retention policy. They stay until someone unlocks or removes them.
- **Immutable** snapshots (DSM 7.2 and later, on models that support it): "Once selected, this snapshot cannot be removed by any means" until the protection period ends. Synology suggests 7 to 14 days. A shared folder that holds one cannot be deleted either.
- Limits: 1,024 snapshots per shared folder on the DSM 7.3 specification page, "exact limits vary by model".

What to look at:

| Question | Why |
|---|---|
| Which shared folders have a snapshot schedule and which have none? | A folder without one has no quick undo |
| What is the retention policy, and how many snapshots exist? | The oldest snapshot decides how long deleted data keeps its space |
| Are there locked or immutable ones, and until when? | They hold space no clean-up can free |
| How much do snapshots use? | On a Btrfs volume, Storage Manager > Storage > Volume > Usage Details lists "Snapshot" as its own line. Per folder, Snapshot Replication > Calculate Size gives a figure, and "The result is an estimation only" |

A shell readout often cannot show snapshot sizes. Then write "Not looked at: snapshot usage. You can read it in Storage Manager > Storage > Volume > Usage Details."

What you never propose as a way to make room: removing a lock, shortening a retention policy, or removing snapshots of a folder whose backup is old. If the owner asks which snapshots could go, list them oldest first with their dates and say what undo they give up. The removal is the owner's.

When the question is "we deleted a lot last week and nothing came back", the usual answer is: recycle bin first, then the snapshot retention time, then the background clean-up schedule (Storage Manager > Storage > Global Settings). State which of the three the readout can and cannot show.

## Recycle bins

[SYN]:

- On by default for a new shared folder. Deleted files move to a folder named `#recycle` inside that shared folder.
- "If the Recycle Bin is disabled, all deleted files will be deleted permanently."
- It can be limited to administrators ("Restrict access to administrators only").
- Emptying: per shared folder ("Empty Recycle Bin"), all at once ("Empty all Recycle Bins"), or on a schedule with a keep rule (Control Panel > Task Scheduler > Recycle Bin task, for example by deletion time or size).
- "Emptying the Recycle Bin may not immediately free up space."

What to look at: which shared folders have the bin on, how big each `#recycle` is, and whether a scheduled emptying task exists and what it keeps.

What to bring:

- A large bin is the cheapest space on the NAS, and emptying it is permanent. It is always the owner's own step. Offer it as "empty the bin of [folder], [size], oldest item from [date]".
- A bin that is off on a folder people work in is a risk worth one line: one wrong delete is final there.
- A scheduled emptying task is a standing delete. Never propose one: one yes would then cover every later delete. Report an existing one and what it keeps. Never propose "empty all" when one folder is the problem.

Whether a delete made over SSH or by a script lands in the recycle bin is not stated in the pages read [not confirmed]. Assume it does not.

## Other places space hides

- **Backup versions stored on the NAS itself** (a Hyper Backup task whose destination is a local shared folder, or another machine's backup files). These are never clean-up candidates here. Their keep rules live in the backup task: [backups.md](backups.md).
- **Duplicates and large files.** The Storage Analyzer package reports them [SYN]: largest files, most recently modified and least recently accessed (up to 200 each), and duplicates (up to a number the owner sets). Two cautions from Synology: "Usage reports do not calculate or record application configuration files and snapshots", and the least-recently-accessed list is only as good as the volume's "Record Access Time Frequency" setting. If the package is not installed, installing it is a change: the owner's yes.
- **File clones and deduplication** can make sums look wrong [SYN]. Report the volume's own figure, not your addition of folder sizes.
