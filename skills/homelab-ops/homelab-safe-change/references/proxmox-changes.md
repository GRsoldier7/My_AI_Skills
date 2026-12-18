# Proxmox changes

Each command is a proposal for the owner's yes. `105` and the storage names are examples. Checked against official documentation and source on 2026-12-16 (Proxmox VE 9.3).

## Contents
- Which way back
- Snapshot
- Backup
- Restore drill
- Real restore
- Limits and disks
- Folders, devices, features
- Locks
- Host upgrade

## Which way back

| Change | Way back |
|---|---|
| Setting of a container | note the old value; `pct set` it again |
| Upgrade or edit inside it | snapshot, undone within hours |
| Anything that rewrites data (database upgrade) | snapshot AND a dump made by the application |
| Disk made larger | none: a container disk cannot shrink; restore a backup |
| Host, storage, network | none from Proxmox; needs a plan and somebody near the machine |

For a VM or the host there is no check script. By hand, and any "no" is a stop:

- **VM:** `pvesh get /nodes/<node>/qemu/200/feature --feature snapshot`, `qm config 200 --current 1 | grep -aE '^((ide|sata|scsi|virtio|virtiofs|efidisk|tpmstate|hostpci|usb)[0-9]+|lock|template):'`, `qm listsnapshot 200`, storage fill, newest backup. Disks with `backup=0` and devices passed through are in no backup. Then `qm snapshot 200 <name>` and `qm rollback 200 <name>`.
- **Host:** no snapshot, no undo from Proxmox. Needs: copies of the files to be changed, tested guest backups on another machine, a console that works without the network.

## Snapshot

Possible only when every disk is on storage that can do it: ZFS, LVM-thin, Btrfs, Ceph RBD. One host folder mounted in the container (`mpN: /path`) makes it impossible. Ask Proxmox: `pvesh get /nodes/<node>/lxc/105/feature --feature snapshot`.

```
pct snapshot 105 pre-upgrade --description "<why>"
pct rollback 105 pre-upgrade --start 1
pct delsnapshot 105 pre-upgrade
```

- Rollback stops the container, drops everything written since, and returns the container's settings to what they were.
- On ZFS you can go back only to the newest snapshot. Take a second one and the first is out of reach until the second is deleted.
- It grows with every change. Old ones fill a thin pool. Give each an end date.
- Running programs are not told. For a database, stop it first or make a dump as well.

## Backup

```
vzdump 105 --storage <backup storage> --mode stop --prune-backups keep-all=1 --notes-template "{{guestname}} before <change>" --protected 1
```

- **`--prune-backups keep-all=1` belongs in every backup made by hand.** Without it `vzdump` applies the storage's own clean-up rule afterwards, and your "safe" extra backup can push out the last good one.

- `stop` is the most consistent, with downtime. `snapshot` has almost none and needs snapshots on the disks that are backed up. `suspend` copies twice and needs local temporary space. Under high availability `stop` is refused: use `suspend`.
- Extra disks are left out unless they carry `backup=1`. Host folders and devices are never in, whether they came as `mpN: /path` or as a hand-written `lxc.mount.entry` line. Proxmox neither warns about the second kind nor lets it block a snapshot.
- `--protected 1` keeps clean-up from removing it. Somebody has to take that off later: write it down.
- Counts when: the task says `OK`, the file is listed, its size is like the last one.

## Restore drill

Proves a backup without touching the live container. It starts a copy, so the copy must not talk to anybody:

1. Pick an unused number and check that it is unused: `pvesh get /cluster/nextid`.
2. Read what is in it: `pvesm extractconfig <volume> | grep -aE '^(rootfs|mp[0-9]+|dev[0-9]+|net[0-9]+|hookscript|lxc\.mount[^:]*):'`. Without the filter it prints passwords from `env`. Note every `mpN` that starts with `/`, every `devN`, every `lxc.mount` line, every `netN` and any `hookscript`.
3. `pct restore 905 <volume> --storage <storage> --unique 1`. This gives it a new network address card and identity.
4. **Before the first start**, cut everything that reaches out of the copy:
   - host folders, devices and hook script: `pct set 905 --delete mp0,dev0,hookscript` (name those that are there);
   - every network card, not only the first: repeat each `netN` value from `pct config 905 | grep -aE '^net[0-9]+:'` with `link_down=1` added;
   - `pct set 905 --onboot 0`;
   - `lxc.mount` lines cannot be removed with `pct set`. Take them out of `/etc/pve/lxc/905.conf` in an editor, and do not print the file: its `env` lines can hold passwords. Check the number in the file name twice.
   - Then read it again: `pct config 905 | grep -aE '^(mp[0-9]+|dev[0-9]+|net[0-9]+|hookscript|onboot|lxc\.mount[^:]*):'`. No `lxc.mount`, no `/path`, no card without `link_down=1`. Otherwise do not start it.
5. Start, look at the data with `pct exec`, write down the date of the newest record.
6. Remove the copy. That is a delete: name the number, check it twice, get the yes.

Without step 4 a copy can send mail, run timers, or write to the same shared folder as the original.

## Real restore

`pct restore` onto an existing number with `--force` destroys the present container first. So:

1. Back up the broken one too. It may hold the only copy of today's data.
2. Restore to an unused number, check it, then swap addresses.
3. Proxmox 9.3 refuses a backup whose guest identity differs from the one at that number. That message protects you from overwriting the wrong container. Do not override it to get on with it.
4. After a failed restore a half-made, locked guest can remain. Look at the task, then at what exists: `pvesm list <storage> --vmid <number>`.

## Limits and disks

```
pct set 105 --memory 4096 --swap 512
pct set 105 --cores 2 --cpulimit 1.5
pct resize 105 rootfs +5G
```

- Look at the real use first, over days. A limit just above the average is a future outage.
- Growing is one-way. Check the pool under it: thin pools promise more than they have.
- For a service inside, limit it in its unit: `MemoryHigh=` slows it, `MemoryMax=` kills it. Set High clearly below Max.
- Swap on a ZFS volume can freeze the server. Use a partition.

## Folders, devices, features

- Host folders for containers live under their own path, such as `/mnt/bindmounts/<name>`. Never `/`, `/etc`, `/var`, and no symlink in the path.
- In an unprivileged container the numbers are shifted: user 0 inside is 100000 outside. Fix rights by giving the folder to the shifted number, not by opening it to all.
- `nesting=1` and `keyctl=1` are for Docker and systemd. `mount=nfs` can hang the host. FUSE in a container is advised against.
- Turning a container privileged is not a fix. Say what it needed the right for.

## Locks

A lock means that a job holds the container, or died while it did. Unlock only when all are true: no active task on the node for that number AND no running `vzdump` at all (a backup of several guests carries no guest number, so a search by number misses it), the last task for it ended, nothing in the process list works on it, and you know which job set it. Then `pct unlock 105`, with a yes.

## Host upgrade

Not a container change: every guest is affected. Read the upgrade notes for that release, have tested backups elsewhere, a time window, and a way in that does not depend on the guests (a console). Use `apt update`, then `apt full-upgrade`. Plain `apt upgrade` can leave the system half upgraded.
