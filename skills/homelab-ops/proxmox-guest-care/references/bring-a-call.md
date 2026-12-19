# Bring a call: the report format

The owner reads this on a phone, between other things. They should be able to answer with one letter per call.

## Rules

1. First line: the date, which readout you read and how old it is, and "Nothing was changed."
2. At most five calls, most urgent first. More findings than five: the rest go in one line, "Also seen, lower priority: ...".
3. One call is one decision. Do not bundle two decisions in one call.
4. Plain English. No shell output, no setting names without a few words of explanation. Real names of guests and storages are fine here: this report goes to the owner only.
5. Every number comes from the readout. No number: write "not known" and what would tell you.
6. Each option carries its risk and its way back. "No way back" is a valid entry and must be said.
7. Option C is always "leave it", with the date you look again and what would make it urgent sooner.
8. Say which option you suggest and why, in one sentence.
9. End with what you need: "yes to A, B or C". A yes covers that one step on that one guest, once. Anything further is a new call. With more than one call in the report, ask for the call number with the letter ("1A"), and read the step back before it is handed on.
10. An option that removes a guest, a guest disk or a snapshot opens with one line on that guest's backup: date, where it lies, test-restored on which date or "no test restore on record". The line stands before the removal, not in "Also seen" and not in a later call. An old, untested or same-disk backup is written as a risk. Never write "there is a backup, so this is safe" about one of those.
11. Backups that lie in the same machine as the guests are never a "Fine" line by themselves. Write what is covered (one failed drive) and what is not (the host), and whether any copy outside the host shows in the readout.
12. "Fine, no call needed" is short: one line per area. "Not looked at" is complete: everything you could not see, and why.

## Template

```
LAB CHECK, [date]. Read from the readout of [time] ([age]). Nothing was changed.

NEEDS YOUR CALL (most urgent first)

1. [What is wrong, one plain sentence, with its number]
   Why it matters: [one sentence]
   A. [least risky option]
      Risk: [..]  Way back: [..]
   B. [next option]
      [If it removes something] Backup of this guest: [date], on [where], [test-restored on (date) / no test restore on record].
      Risk: [..]  Way back: [..]
   C. Leave it. I look again on [date]. Sooner if [trigger].
   I suggest [letter] because [reason].
   I need from you: yes to A, B or C.

FINE, NO CALL NEEDED
- [area]: [one line]

NOT LOOKED AT
- [what], because [why]. To close this: [what would let me look].
```

## Filled example (every name and number is made up)

```
LAB CHECK, March 3. Read from the readout of 6:05 this morning (2 hours old). Nothing was changed.

NEEDS YOUR CALL (most urgent first)

1. The storage that holds the guests' disks is 92% full (460 of 500 GB).
   Why it matters: when it fills, every container and VM on it gets write errors and data can be damaged.
   A. Give back space that guest 204 already deleted (a trim of that one container, the largest).
      Risk: extra disk load for a few minutes.  Way back: none needed, nothing is removed.
   B. Remove the older snapshot of guest 204, from January (it holds old data).
      Backup of this guest: from last night, on the backup store, no test restore on record.
      Risk: the way back to January for that guest is gone, and its backup is unproven.  Way back: none.
   C. Leave it. I look again tomorrow morning. Sooner if it passes 95%.
   I suggest A first, then a new readout, because it removes nothing.
   I need from you: yes to A, B or C.

2. Guest 310 has no backup and is in no backup job.
   Why it matters: any fault in it would be permanent.
   A. Add it to the nightly job (it needs about 12 GB on the backup store, which has 300 GB free).
      Risk: slightly longer nightly run.  Way back: take it out of the job again.
   C. Leave it. I list it again in the next check.
   I suggest A.
   I need from you: yes to A or C.

Also seen, lower priority: the backup store is a second drive in the same machine, which covers one failed drive and not the loss of the host, and the readout shows no copy outside the host. 14 updates wait on the host since February 20, one of them a kernel.

FINE, NO CALL NEEDED
- Backups: 11 of 12 guests have a backup from last night.
- Backup store: 40% full, on its own drive.

NOT LOOKED AT
- Drive health, because the readout does not read it. To close this: a look-only check of the drives' own records.
- Whether any backup restores, because no test restore is on record. To close this: a test restore of one guest to a spare ID, which I can prepare for your yes.
```
