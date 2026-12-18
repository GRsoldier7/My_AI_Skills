# Service upgrades

Checked against official documentation on 2026-12-16.

## Contents
- Before any upgrade
- Debian and Ubuntu packages
- Docker Compose
- Databases
- Clean-up
- When it fails

## Before any upgrade

1. Write down the exact running version, from the program itself.
2. Read the release notes of every version in between, not only the newest. Look for: data changes that cannot be undone, removed settings, a step that must be made in order.
3. Find out how this thing was installed (package, Compose, script, single file). Upgrading the wrong way makes a second copy that nobody maintains. Check the method on the machine: a checklist can be wrong.
4. Never jump over a major version unless the maker says that it works.
5. Way back: snapshot for minutes to hours, backup for later. If the new version rewrites its data, the old program cannot read it: the way back is then old program AND old data together.

## Debian and Ubuntu packages

Look first: `apt list --upgradable`, and `apt-get -s upgrade` for a dry run. After: `systemctl --failed`, and whether `/run/reboot-required` exists (Ubuntu and some Debian set-ups). On the Proxmox host itself use `apt full-upgrade`.

Hold one package back with `apt-mark hold <name>` and record why, with a date. A forgotten hold is an unpatched hole.

## Docker Compose

1. Note what runs now, with its digest: `docker compose images`, `docker image inspect --format '{{index .RepoDigests 0}}' <image>`.
2. Put a fixed version or digest in the file. `latest` cannot be rolled back, because nobody knows what it was. A digest (`image@sha256:...`) is exact.
3. Pull before stopping: `docker compose pull <service>`. Then `docker compose up -d <service>`.
4. Compose replaces the container and keeps mounted volumes. Anything written elsewhere inside it is gone. Look at the volume list before, not after.
5. Roll back: the old digest in the file, then `up -d` again. If the data was migrated, put the old data back too.
6. Keep the old image until the new one has proved itself.

Give logs a limit, or they fill the disk. The default driver does not rotate:

```
logging:
  options: { max-file: "3", max-size: "10m" }
  driver: json-file
```

It counts for containers made after the change.

## Databases

A disk snapshot of a running database is like pulling the plug: it will often recover, but do not bet on it. Make a dump with the database's own tool, look at its size and its last lines, and store it outside the container. Minor version: package or image upgrade. Major version: the maker's own migration steps, tried on a restored copy first.

## Clean-up

Full disk before an upgrade: find what fills it (homelab-access-diagnosis). Safe after a look: package cache with `apt-get clean`, old journals with `journalctl --vacuum-size=500M`, unused images with `docker image prune`. Volumes, backups, databases and anything named `data` are never clean-up. Each delete needs a yes.

## When it fails

Keep the evidence (log lines, versions) and go back first. Investigate on a restored copy, not on the service that people wait for. "It nearly works" after the agreed time is a rollback.
