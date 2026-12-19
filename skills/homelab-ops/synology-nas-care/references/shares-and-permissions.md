# Shared folders and who can reach them

Marks: **[SYN]**, **[ours]**, **[not confirmed]** as in [health-and-space.md](health-and-space.md).

A permission review is a look and a list. Every change it leads to (removing a user from a group, narrowing a mount rule, switching a service off) can lock a person or a machine out, so each one is a proposal with its way back.

## How DSM decides [SYN]

- Three levels per user or group on a shared folder: **Read/Write**, **Read only**, **No access**.
- When a user and one of their groups disagree: "No access (NA) > Read/Write (RW) > Read only (RO)". So one No access wins over everything, and Read/Write through any group beats a Read only set on the user.
- Shared folder permissions are based on Windows ACL by default. Finer rules can sit on single folders and files and are inherited downward.
- Members of the **administrators** group have "the same rights as the default admin account".
- "Advanced Permissions" on a shared folder (no browsing, no changing existing files, no downloading) "do not apply to users who belong to the administrators group".
- Applications are allowed or denied per user and group, and "Deny > Allow".
- Hiding a shared folder only hides it. It "remains accessible ... for authorized users".

Where the owner reads the real result, not the settings [SYN]:

- The **Preview** column when editing a user: "the user's actual shared folder access privileges, according to current settings and groups".
- **Permission Inspector** on a file or folder (File Station > Properties > Permission > Advanced options). It does not count the "Advanced Share Permissions" setting.

## What to look at

| # | Look | Call when [ours] |
|---|---|---|
| 1 | Who is in the administrators group | Anyone the owner does not name at once. A service or bot account there. More than the people who manage the NAS |
| 2 | Is the default `admin` account or the `guest` account switched on | Either is on without a reason the owner gives |
| 3 | Per shared folder: who has Read/Write, who Read only | A folder everyone can write to. An account that needs to read and has write |
| 4 | Accounts made for a machine, a script or a bot | Rights beyond the folders it needs. Application access it does not use. Membership in administrators |
| 5 | Network mount rules (NFS) per shared folder | See below |
| 6 | Which services are on: SSH, Telnet, FTP, SFTP, rsync | A service that is on and that nobody names a use for |
| 7 | Recycle bin access | A bin that every user can browse on a folder with private files, where it should be administrators only |
| 8 | Backup destinations and the never-touch folders | Any account besides the backup's own that can write there |
| 9 | Scheduled tasks and the user each runs as (Control Panel > Task Scheduler) | A task that runs as root, does not match the pointer file's "Report task" line in every part and is not on its list of other root tasks the owner knows. A root-run task whose script calls a file another account can change. A root-run task on the pointer file's list of other root tasks the owner knows is reported in one line as "known to the owner, text not checked", never as an agreed report task, and under the same first-sight and changed-line rule as the Report task line ([access-without-ssh](access-without-ssh.md), rule 6). A task whose output a bot reads never goes on that list. If a task on that list makes a report you read, it is a finding at rank 6 and that report is "not looked at". Jobs not made in Task Scheduler are not in this look: list them under Not looked at. |

Synology gives the options, not a rule for how wide access should be [not confirmed], so the "call when" column is our own judgement. Say that in the report when the owner asks why.

## Network mounts (NFS)

What a rule holds [SYN]: the client (one address, a wildcard such as `*`, or a network range), the privilege (read only or read/write), a "squash" setting, and a security type.

- **Squash** decides who the client's users become on the NAS: "No mapping" keeps them as they are, "including root users"; "Map root to admin" turns the client's root into the NAS admin; "Map all users to admin" gives every user of the client "access privileges ... equivalent to the admin user".
- With the AUTH_SYS security type the client's user and group numbers are what the NAS checks [SYN]. So whoever controls the client machine controls who they are on the share [ours].
- Synology suggests `*` as the client only as a step while troubleshooting a failed mount.

Call when [ours]:

- The client is `*` or a whole network where one machine would do.
- The rule is read/write and the client only reads.
- "Map all users to admin" or "Map root to admin" on a folder that holds more than that one client's own files.
- A rule names a machine that no longer exists.

Narrowing a rule can stop a running service on the client (a backup job, a media library). So the proposal names the client, what it does there, the new rule, and the old rule as the way back. The owner changes the rule in DSM; you hand over the steps.

## An account for the report task's script

No bot signs in with this account.

The least it needs, assembled from Synology's separate steps [SYN] (there is no single Synology recipe for it [not confirmed]):

1. A normal user, in the `users` group only. Never in administrators.
2. Shared folders: Read only on the folders it must read, No access on all others. Check the Preview column.
3. Applications: Deny all.
4. A long random password that no person needs to remember. It is never written into a skill, a script, a chat or a repository.

Such an account cannot sign in over SSH. That is by design: [access-without-ssh.md](access-without-ssh.md).

## How to bring it

```
Access review of [date]. Nothing was changed.
1. [account or rule]: can [do what] on [which folder]. Needs: [what it really uses].
   Proposal: [the narrower setting]. Risk: [what could stop working]. Way back: [the old setting].
Fine: [n] accounts and [n] rules need no change.
Not looked at: [what the readout did not show, and the DSM screen that shows it].
```

Never paste a full user list or a full rule table into a report that leaves the owner's chat.
