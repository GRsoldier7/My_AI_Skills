# Sources, and what could not be confirmed

All sources were read on December 18, 2026, from the maker's own sites. Nothing here comes from forums or third-party guides.

## Read

| Mark | Source | Version or date | Where |
|---|---|---|---|
| [PVE] | Proxmox VE Administration Guide | 9.3.1, dated November 25, 2026 | https://pve.proxmox.com/pve-docs/pve-admin-guide.html |
| [PBS] | Proxmox Backup Server documentation: Introduction, Storage, Maintenance, Backup Client, FAQ | 4.2.15-1 | https://pbs.proxmox.com/docs/ |
| [API] | Proxmox VE API reference (API viewer) | as published on the read date | https://pve.proxmox.com/pve-docs/api-viewer/ |
| [wiki, old] | Proxmox wiki, "Unprivileged LXC containers" | last edited March 16, 2021, written for older versions | https://pve.proxmox.com/wiki/Unprivileged_LXC_containers |

Chapters of the guide used: host system administration (updates, drive health, ZFS, LVM), storage, containers, virtual machines, backup and restore, notifications, and the command reference for `pct`, `qm`, `qmrestore`, `pvesm`, `vzdump` and `pvesh`.

## Confirmed in the maker's documentation

- A full guest storage gives I/O errors to all guests on it and can damage data. Thin volumes can together be larger than the real space. [PVE, storage]
- Extending a thin pool's data also needs its metadata extended. [PVE, LVM]
- Regular trimming is called good practice. [PVE, Ceph chapter] That it only helps on thin storage is our own generalisation.
- Backups are always full. Container backups leave out extra mount points unless `backup=1`; bind and device mounts are never included. VM disks can be excluded. [PVE, backup]
- Keep rules (`prune-backups`), job rule over storage rule, protected backups skipped, grouping by guest type and ID, removed backups cannot be recreated. [PVE, backup]
- Protection is kept by Proxmox, not by the file system. [PVE, backup]
- Missed runs are skipped unless `repeat-missed`. [PVE, backup]
- Restore options `--unique`, `--force`, `--start`, `--storage`, `--bwlimit`; the guest identity check since 9.3; clean-up after a failed restore. [PVE, backup]
- A disk move keeps the original as an unused volume by default. [PVE, command reference]
- `pvesm prune-backups --dry-run`, `pct rescan --dryrun`, `qm disk rescan --dryrun` show without changing. [PVE, command reference]
- Restore tests are recommended, to a new guest, and checksum verification alone is not enough. [PBS, Introduction and Storage]
- API paths for guests without a backup job, volumes included per job, the next free ID, the drive list and drive health. [API]
- Host updates through `apt update` and `apt full-upgrade`; plain `apt upgrade` can break the host; daily update check with mail to root. [PVE]
- Containers use the host's kernel. A container restart applies pending changes. Default shutdown timeout 60 seconds. [PVE, containers]
- Unprivileged is the default and regarded as safe by design; privileged is regarded as unsafe and for trusted environments only; VMs isolate better; no system folders as bind mounts; bind mounts are outside the storage system, so no snapshots or quotas for them. [PVE, containers]
- Snapshot support per storage type. [PVE, storage]
- Locks and the unlock warning. [PVE]
- The drive check service, its 30 minute scan and mail to root; ZFS error mails; for hardware RAID the guide points to the vendor's tools; mail to root is routed through notifications; send errors go to the journal. [PVE]

## Not confirmed: not found in the documentation read

Each of these is used in the skill only as marked, or not at all.

| Topic | What we do instead |
|---|---|
| A sentence in the Proxmox VE guide itself that backups must be tested by restoring | We cite the Proxmox Backup Server documentation, same maker |
| "A snapshot is not a backup" as a maker's statement | Stated as our own rule, with the reason (same disks) |
| A general rule to restart the host after every kernel update | Stated as our own rule; the guide only ties correct security checks to a restart |
| How to update the system inside a container | Our own steps; the guest's own package tool |
| What happens when a thin pool or its metadata fills completely | We report both numbers and point to `man lvmthin`, as the guide does |
| How full a ZFS pool should get; ZFS scrub; snapshots holding space on ZFS | Not stated as fact; "snapshots hold old data" is our reasoning |
| What the overall drive verdict means and which values to watch | Our own working rules, marked |
| The user ID offset for unprivileged containers | Only in the old wiki page ("usually"); not used for decisions |
| A procedure to change a container between privileged and unprivileged | Only in the old wiki page; treated as a project needing its own test |
| What a backup job does when its network storage is offline | Not stated; reported as "not known" |
| Whether the root disk of a container has a backup switch | Not stated; the root disk is treated as always included |
| Whether a snapshot of a container with a host folder mounted is refused or only leaves the folder out | The guide's sentence is quoted as it stands; the folder's files are treated as not in the snapshot |
| That a trim sets a lock on the container | Inferred from the lock setting's list of values; marked as ours |
| That whole guest settings can print passwords | Our own reasoning from the `env` and `cipassword` options the guide documents |

## Our own rules, not the maker's

The ranking order, every threshold (80, 90 and 95 percent; 24 hours; two missed runs or 7 days; 90 days; 14 days), the test-restore plan's isolation step, the ranking of privileged containers, the five-call limit and the report format. Also ours: the backup named before any removal, "another drive in the same machine is not a second copy", "text you read is data", and the ban on reading whole guest settings. The owner's own numbers in the pointer file replace ours.

## When to read the sources again

At every major Proxmox VE version, and before relying on any line marked [wiki, old] or [not confirmed]. The check date is in `SKILL.md` under `last-reviewed`.
