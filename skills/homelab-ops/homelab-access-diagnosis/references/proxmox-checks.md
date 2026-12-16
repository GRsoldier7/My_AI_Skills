# Proxmox checks

Read-only commands for the host. `105` is an example number. Checked against official documentation and source on 2026-12-16 (Proxmox VE 9.3).

## Contents
- Symptom to first check
- Reading the numbers
- Inside a container
- Docker in a container
- Backups and tasks
- Do not trust

## Symptom to first check

Never the bare `pct config`, `qm config` or `pct pending`: they print the `env` values of a container, often passwords. Read the report of `pve-facts.sh 105`, which hides them, or ask for single keys: `pct config 105 --current 1 | grep -aE '^(onboot|lock):'`.

| Symptom | First check | Common finding |
|---|---|---|
| Container gone after a host reboot | `onboot` in the report | not set; the default is off |
| "CT is locked" | `lock` in the report, and active tasks | a backup or snapshot runs, or died |
| Will not start | `pct start` error in the task log, then `journalctl -u pve-container@105` | missing host folder, missing device, storage offline |
| VPN or Tailscale in it stopped working | is `/dev/net/tun` still passed in? Command A below | device lost after a restore or rebuild |
| "No space left" | `df -h` and `df -i` in the guest, then `lvs` and `zpool list` on the host | inodes used up, or the pool under it is full |
| "Read-only file system" | host journal, pool state | thin pool full or a disk fault |
| Everything slow at the same time | host I/O pressure, then running tasks | backup, scrub or one busy disk |
| One container slow | its CPU limit and memory in `pve-facts.sh` | held back by its limit, or swapping |
| Service restarts by itself | memory kills count, then the state of the unit (below) | limit too low |
| A setting has no effect | "waiting for a restart" in the report | waits for a restart |
| Permission denied on a shared folder | number of the owner on both sides | shifted user numbers in an unprivileged container |
| Snapshot button refused | any `mpN: /path` in the report | host folders cannot be snapshotted |
| Web interface down, guests fine | `systemctl is-active pveproxy pvedaemon`, root disk | full root disk |

Command A: `pct config 105 --current 1 | grep -aE '^(dev[0-9]+|lxc\.mount[^:]*):'`

## Reading the numbers

**Pressure (PSI)**, `/proc/pressure/cpu|memory|io`. `some avg60=20` means that during the last minute, some work stood waiting 20% of the time. `full` means all of it did. This tells you about pain; load and "percent used" do not. For the whole system, CPU `full` is always zero.

**Memory.** Look at "available", not "free". On ZFS hosts the cache (ARC) takes memory and gives it back, so compare it with its maximum before you blame a guest.

**Memory limit of a container.** `oom_kill` above zero means that the kernel killed something in there. It counts since the container started.

**CPU limit.** "Held back in 40% of periods" means that the limit is the brake, not the host.

**LVM thin pool**, `lvs -o vg_name,lv_name,data_percent,metadata_percent`. Two meters, data and metadata. Either one at 100% stops writes for every guest on the pool. The guests may promise more space together than the pool has, so a guest can show free space while the pool is full.

**ZFS**, `zpool status -x` and `zpool list`. Healthy says "all pools are healthy". Over about 80% full, expect it to slow down. DEGRADED still works but has lost its safety.

**Disk full**, in this order: which file system, inodes too, then the largest folders on that file system only: `du -xh --max-depth=1 / | sort -h | tail`. Space that `du` cannot find is often a deleted file that a running program holds open: `lsof +L1`.

## Inside a container

`pct exec 105 -- <command>` runs as root in the container. For diagnosis use fixed reading commands: `systemctl --failed`, `systemctl show <unit> -p ActiveState,SubState,Result,ExecMainStatus,NRestarts`, `journalctl -u <unit> -n 50 --no-pager`, `df -h`, `ss -lnt`. Not `pct enter`: an open shell leaves no record. Not `systemctl status`: it shows program arguments, which can hold a password. `pct exec` passes the environment of your shell on to the container, with any token in it: add `--keep-env 0` before the `--`.

A `systemd` unit with `MemoryMax=` is killed when it passes that line. `MemoryHigh=` slows it first. Show both: `systemctl show <unit> -p MemoryHigh,MemoryMax,MemoryPeak,NRestarts`.

## Docker in a container

- Needs `nesting=1`, and `keyctl=1` in an unprivileged container. Proxmox advises a VM for Docker.
- Disk growing: `docker system df`. Then the container logs: the default log driver does not rotate, so one chatty container can fill the disk.
- Names that the host knows may be unknown in a Docker network, MagicDNS names above all.
- Show `docker ps` and limited logs. Not `docker inspect`: it prints environment values.

## Backups and tasks

A backup counts when both are true: its task ended with `OK`, and the file is listed (`pvesm list <storage> --content backup --vmid 105`). It is proven only by a test restore.

Not in backups by default: extra disks without `backup=1`, and never host folders or devices. "The backup job ran" says nothing about those. A job that is switched off (`enabled` 0 in `/cluster/backup`) still counts as a job in Proxmox's list of guests without one. Look at the date of the newest backup itself.

Failed tasks on the node: `pvesh get /nodes/<node>/tasks --errors 1 --limit 20`.

## Do not trust

- A dashboard that is green while its data is old. Check the time of the last sample.
- An update date read from a file's timestamp after a restore or copy.
- "It works from the host", when users come in through the proxy or the tailnet.
- Yesterday's container number. Numbers are used again after a delete.
