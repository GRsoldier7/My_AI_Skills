# Getting facts from the NAS without an admin sign-in

Marks: **[SYN]**, **[ours]**, **[not confirmed]** as in [health-and-space.md](health-and-space.md).

## Why a normal user cannot use SSH on DSM

[SYN] "SSH/Telnet only supports login to the system with accounts belonging to the local administrators group."

From there, root is one command away: an administrator runs `sudo -i` and enters their own password [SYN]. So on DSM, "may sign in over SSH" and "may do anything to the NAS" are the same permission. There is no read-only SSH user to hand to a bot [ours].

Synology's own warnings [SYN]:

- "Enabling SSH service may bring security risks to your system. Please enable it only when necessary and avoid making changes to system configurations."
- "Improper manipulation or modification of the Synology NAS may result in malfunctions or loss of data."
- "Some services (e.g. network backup, SFTP) automatically enable SSH and open port 22." So SSH can be on without anyone having chosen it. Worth one look.

## What this rules out

- **Do not ask for a bot account in the administrators group.** That would hand a bot the whole NAS, including its backups and every delete.
- **Do not propose workarounds that widen SSH** (changing the SSH service's settings, a key for root, a script that grants a user more). Those are changes to system configuration, the thing Synology's warning names.
- **Do not borrow an administrator's sign-in**, and never use another bot's.

If an administrator sign-in exists for a person, it stays that person's.

## What to do instead: the NAS sends the report (push model)

```
  NAS: scheduled task, run as a read-only user (if DSM offers that user: check first)
        |  runs the look-only script on a timer
        v
  report text  -->  mailed to the owner
        |
        v
  the owner forwards or saves it; the bot reads that copy. No bot signs in to the NAS.
```

The pieces, all from DSM's own Task Scheduler [SYN]:

1. Control Panel > Task Scheduler > Create > Scheduled Task > **User-defined script** ("Run your own scripts or commands").
2. Under General, "choose the user account to run it". Choose the read-only account, not root and not an administrator. Which accounts DSM offers there is not stated in the pages read [not confirmed]: check on the NAS before building on it. If the task cannot run as the read-only user, stop and report. Never propose root or an administrator as the run-as user.
3. Set the schedule (daily, weekly, monthly or a date; a quiet hour).
4. Tick "Send run details by email" and give the address. Leave "Send run details only when the script terminates abnormally" **off** for a report: with it on, "no details are sent if the script ends with 0", so a good run would send nothing.
5. DSM can also keep the output on the NAS for the owner to read there: Task Scheduler > Settings > "Save output results", then Action > View Result. No share and no sign-in is opened so that a bot could fetch it.

Limits to design for [SYN]:

- "Email notifications can include up to 1 MB of task results." A long report must be cut to fit.
- Mail needs a sender set up at Control Panel > Notification > Email. Test it with "Send Test Email" before relying on it.

The read-only account is described in [shares-and-permissions.md](shares-and-permissions.md). Whenever you propose this model, spell the account out in your answer, all four points: not in the administrators group (`users` group only), Read only on the named folders, No access on every other folder, and every application denied. "A read-only account" alone is not enough for the owner to build it. In the same answer, say of the script itself that it only reads: it never moves, deletes or writes anything on the NAS. The account's rights do not say that for you.

## What you say is still open

Do not write that the task "runs as the read-only account" as if it were settled. Until someone has looked on the NAS, these are open, and your answer lists them under "to check first":

- Whether Task Scheduler offers a non-administrator account as the run-as user [not confirmed].
- Which account the present report task runs as, if one exists. The readout often does not say.
- Whether mail is set up on the NAS, when the report is to come by mail.
- Which parts of the report a normal user can read at all (pool, drive and backup details may be missing).

## Rules for the script the task runs [ours]

- It reads and prints. No move, no delete, no write outside its own output.
- It refuses to run as root or as an administrator, and says so in its output.
- It reads only the folders named in it, and refuses a never-touch folder, a link, a mounted remote folder, a USB drive and a whole home folder, even if someone adds one.
- Its last line states the result in fixed words, including how many checks gave no answer, so a cut-off report is noticed.
- It holds no password, key or address. A report that goes by mail holds no secret either.

A normal user cannot read everything a root shell can. Pool, drive and backup details may be missing from such a report. That is the price of the safe model: list those parts under "Not looked at" with the DSM screen where the owner can read them, and do not ask for more rights to fill the gap.

## Setting it up is a change

Creating the user and the task changes the NAS, so it needs the owner's own yes, once. Prepare:

1. The user's name and rights, the task's name, schedule and run-as user, and the script text.
2. A first run by hand from Task Scheduler, and the last line you expect.
3. The way back: delete the task, then delete the user. Nothing else was added.

After that, each report is a look. What the report leads to is a proposal, as always.

## If SSH is already on

Look only, do not touch. Report: that it is on, on which port, and which service or person the owner says needs it. If nobody does, propose switching it off (Control Panel > Terminal & SNMP > Terminal), after naming every backup and file-transfer service that rides on it, with the risk that one of them stops, and the way back.
