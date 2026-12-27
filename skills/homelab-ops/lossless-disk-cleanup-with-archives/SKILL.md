---
name: lossless-disk-cleanup-with-archives
description: "Frees disk space without losing data: archive duplicate or unused copies losslessly, verify every entry against its original and confirm the archive lists, then remove only verified originals and keep the archive as the restore path. Use for low-disk cleanup or a recurring storage sweep."
metadata:
  version: "1.0.0"
  domain-category: homelab-ops
  last-reviewed: "2026-12-26"
---

## Goal
Free disk space with zero data loss. Every removal must be restorable from a verified archive. Never delete what you cannot restore.

## Steps
1. Measure first. Run `df -hT -x tmpfs -x devtmpfs` and `df -i` on the affected mounts, then `du -xh --max-depth=2` on the largest trees. Record used %, free GB and inode use before any change.
 - Why: sizes decide what is worth the work, and `-x` keeps du on one filesystem.
2. Find candidates. Look for duplicate trees, rebuildable caches (node_modules, .venv, venv, __pycache__, .pytest_cache, .next, dist, build, .cache, .mypy_cache, .ruff_cache, .turbo), temp files, rebuildable downloads, old logs and copies of code that also exist elsewhere. Use `find -xdev ... -prune` so pruned directories are not descended into.
 - Pitfall: matching a name is not proof of duplication. Compare contents before calling anything a copy.
3. Classify each candidate before touching it:
 - Throwaway (temp or rebuildable): may be removed directly after an age check.
 - Duplicate of a copy that stays elsewhere: archive, verify, then swap.
 - Unique or owner data (notes and vaults, databases, chat history, other agents' folders, secrets, config): never remove without the owner's explicit yes for that action. Report only.
4. Check for live use. Before removing a directory, scan `/proc/*/cwd`, `/proc/*/exe` and open file descriptors for paths under it.
 - Why: removing a live working directory breaks a running job.
5. Archive losslessly. Use `tar` with xz or zstd, one archive per candidate set. Write the archive somewhere that is not being removed, and check free space for the estimated archive size plus margin first.
 - Pitfall: a write onto a nearly full disk can fail partway. Check the exit code of every step.
 - Do not use lossy formats. Keep symlinks as symlinks and do not dereference them unless needed.
6. Verify before any deletion:
 - `tar -tf` (or `tar -tJf` / `tar -tI zstd -f`) must exit 0. A readable listing proves the archive opens, not that contents match.
 - For each regular file, compare the SHA-256 of the original with the SHA-256 of the same entry streamed out of the archive. Also compare file count and total bytes.
 - Why: a listing proves structure, and a per-entry hash proves content.
 - Never extract over the original. If you extract to check, use an empty scratch directory outside the source.
7. Remove only verified originals.
 - Recheck size and mtime right before each removal. If either changed since verification, skip that file.
 - Remove an entry only when its hash matched. Any mismatch or missing entry means stop and keep the original.
 - Remove the directory tree last, and only if every entry matched.
8. Keep the archive as the restore path. Write a manifest next to it with path, size and SHA-256 for each entry. Keep archives until the owner decides otherwise. Archives use disk too, so count their size in the result.
9. Confirm. Rerun `df` and check that the freed space appears. Log the job with before and after numbers, archive paths and archive sizes.
10. Automate a recurring sweep, only after a dry run and one supervised manual run:
 - Use a script with a fixed allowlist of throwaway paths. It deletes only those, filtered by age, and reports everything else.
 - Pitfall: a generic delete-old-files rule can reach notes or databases. Do not glob into data or vault directories, and exclude any path containing vault or database markers.
 - Alert on: disk above a high-water mark (for example 80%), growth above a set amount in one day, and other storage above a threshold.
 - Write a state file with each run's results.

## Approvals
- Deleting unique or owner data needs the owner's explicit yes for each action.
- Archive-then-remove of verified duplicate copies of your own work may proceed. Report it afterwards.
- Never weaken approval rules to make a cleanup pass.

## Reporting and checks
Report:
- Before and after used % and free GB.
- Each archive, its size and where it is kept.
- What was removed, and what was kept and why.
- The restore path.
- Anything that needs an owner decision.

State plainly when a removal has no backup, and only do that when the content is public and can be downloaded again.
