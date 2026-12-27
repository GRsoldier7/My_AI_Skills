# Drive health

Marks: **[PVE]** Proxmox VE Administration Guide. **[API]** Proxmox VE API reference. **[ours]** our own rule. **[not confirmed]** not found in the maker's documentation. Details in [sources.md](sources.md).

## What the host does by itself

- The drive check tool (smartmontools) is installed. Its service scans the drives every 30 minutes and "sends an e-mail to root if it detects a problem" [PVE].
- For ZFS, a second service mails pool errors to root [PVE].
- Mail to root becomes a notification that is passed on by the notification rules, by default to the address of the root user [PVE].
- For drives behind a hardware RAID card the guide points to the card maker's own tools [PVE]. Treat such drives as not looked at until those tools are read [ours].

## Does the warning reach a person?

This is the first drive-health question, before any number. A host can watch its drives perfectly and tell nobody.

- Is an address set for the root user, and is it one that someone reads?
- Is there a notification target that works? A failed send is written to the system journal, not shown in a task [PVE].
- If the readout cannot answer this: "Not looked at: whether drive warnings reach anyone." Suggest a test notification, which is the owner's step.

## Looks that change nothing

Only when the pointer file lists them.

| Look | Shows |
|---|---|
| `smartctl -a /dev/sdX` | The drive's own health record [PVE] |
| API `/nodes/{node}/disks/smart` | "Get SMART Health of a disk." [API] |
| API `/nodes/{node}/disks/list` | The drives and what the host knows about each [API] |
| `zpool status` | Pool state, each drive's read, write and checksum error counts, and "errors: No known data errors" when clean [PVE] |

A long self-test is not a look. It loads the drive for hours and is the owner's call [ours].

## How to read it

The guide does not say what the overall verdict means or which values to watch [not confirmed]. Our working rules [ours]:

- An overall verdict of failed: bring a call today. A failed verdict is late news.
- A passed verdict is weak good news. Drives fail with it. Look at counts of reallocated, pending and uncorrectable sectors: any number above zero that rises between two readouts is a finding.
- For solid state drives: the wear or life-left value, when the drive reports one.
- For a ZFS pool: any state other than online, or any error count above zero, is a finding. A degraded pool still serves data and has no spare safety left: the next drive failure can take the pool.
- Compare with the last readout. A trend is worth more than one number. With one readout, say "trend not known".

A regular full read of a ZFS pool (a scrub) is common practice, but the guide read here does not describe it [not confirmed]. Report whether one ran recently if the readout shows it. Do not invent a schedule.

## When the readout has no drive health at all

Say so in "Not looked at", every time, until it is added. Do not let a missing section turn into silence. One line:

```
Not looked at: drive health. The readout does not read it. A look-only check of the drives' own records would close this.
```

## What you propose, never do

- Replacing a drive, taking a drive out of a pool, clearing error counts, starting a long self-test or a scrub.
- Before any drive is replaced in a pool with no spare safety: is there a fresh backup of every guest on it? That question goes first in the call.
