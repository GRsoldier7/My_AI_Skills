# Bring a call: the report format

The owner reads this on a phone, between other things. They should be able to answer with a call number and a letter, such as "2A".

## Rules

1. First line: the date, the age of the readout, and "Nothing was changed."
2. At most five calls, most urgent first. More than five means the top five now and the count of the others.
3. One call is one decision. Do not bundle "empty the bins and shorten the snapshots".
4. Plain words. "The group of drives lost one member" before "the pool is degraded". No shell output, no file paths longer than needed to name the thing.
5. Every number comes from the readout, with its unit. No "about" unless the readout says about.
6. Every option has its risk and its way back. "No way back" is a valid entry and must be written out.
7. The least risky option is A: an option with a way back comes before one without. "Leave it" is always an option, with the date you look again.
8. Say what you suggest and why, in one sentence.
9. Never promise freed space. Write "up to", and name what still holds it.
10. "Fine" items get one line each. "Not looked at" lists every gap, with the DSM screen where the owner can read it.
11. Real names appear here and in the pointer file, nowhere else: not in a shared note, not in a history line.
12. An option the rules forbid right now is not offered. No quarantine batch above the fullness limit, with a stale backup or on a NAS that is not Healthy: say that it is held back and why.

## Template

```
NAS CHECK, [date]. Read from the readout of [time]. Nothing was changed.

NEEDS YOUR CALL (most urgent first)
1. [What is wrong, one plain sentence, with its number]
   Why it matters: [one sentence]
   A. [least risky option] Risk: [..] Way back: [..]
   B. [next option] Risk: [..] Way back: [..]
   C. Leave it. I look again on [date].
   I suggest [letter] because [reason]. I need from you: [call number and letter].

FINE, NO CALL NEEDED
- [one line each]

NOT LOOKED AT
- [what, why, and where you can read it in DSM]
```

## A filled example

All names and numbers here are made up.

```
NAS CHECK, March 3. Read from the readout of 6:10 this morning. Nothing was changed.

NEEDS YOUR CALL (most urgent first)
1. The nightly backup task "task-1" has not finished a run since
   February 19 (12 days). Its status reads "Suspended".
   Why it matters: anything changed in the last 12 days exists only on the NAS.
   A. You open Hyper Backup and let the task continue. Risk: it runs for hours
      and slows the NAS. Way back: you can suspend it again.
   B. Leave it. I look again tomorrow morning.
   I suggest A, this evening. I need from you: 1A or 1B.

2. Volume 1 is 91% full (6.4 of 7.0 TB). On February 24 it was 84%.
   Why it matters: Synology's advice is to stay under 80%; a full volume
   causes errors.
   A. Leave it until call 1 is done. I look again on March 5.
      Risk: it keeps filling. Way back: not needed.
   B. After the backup has run: you empty the recycle bin of "share-a"
      (310 GB, oldest item from last June). This step is yours, in DSM.
      Risk: those deleted files are gone for good. Way back: none.
      Up to 310 GB comes back, after the snapshots from before that day
      have run out (yours are kept 14 days).
   I suggest A now and B once the backup is fresh. I need from you: 2A or 2B.
   Held back: a quarantine batch from this week's report. The volume is
   above the limit for moves and the backup is 12 days old. A move would
   also free no space.

FINE, NO CALL NEEDED
- Drive group: all four members up.
- Snapshots: every shared folder on the list has one from last night.
- No clean-up batch is waiting for release.

NOT LOOKED AT
- Drive health tests: not in the readout. You can read them in
  Storage Manager > HDD/SSD.
- Backup integrity check: no result in the readout. You can read the
  last one in Hyper Backup, on that task.
```

## After the answer

- A yes to an option covers that option, once. Read the exact step back before anything happens. A yes given to an older readout lapses when a newer one shows a different state: ask again.
- A delete, a bin empty, a removed snapshot or backup version, a restore, a repair, a drive swap, a DSM update, a keep-rule change, a quarantine move or move back, and creating, changing, running by hand, switching on or off or deleting any scheduled task, user, group membership, shared folder, folder permission or mount rule are the owner's own steps: hand over the exact DSM steps. Anything else approved that needs DSM's administrator screens is handed over as DSM steps too. Only a step that needs no administrator's rights on the NAS goes through `homelab-safe-change`.
- A "leave it" gets the look-again date into your notes.
- No answer is not a yes. Ask once more at the next check, then keep it in the list.
