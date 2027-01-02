#!/usr/bin/env python3
"""Check repository names against a saved copy of the revoked-skills list. Offline: reads files, never the network.

Used by scout.py. By hand: python3 -I revoked.py --list revoked-skills.json [--repos names.txt] [owner/repo ...]
Exit:  0 clean | 1 a repository is revoked | 2 a name could not be checked, or wrong usage | 3 list not usable, nothing was checked
Only 0 means go on. Every other answer means: do not download.
"""
import argparse
import json
import re
import sys

KNOWN_SIZE = 350  # entries on Jan 1, 2027; a shorter list may be cut off, so a person looks first
MAX_BYTES = 20_000_000
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,38}/[a-z0-9_.-]{1,100}")
PREFIX = re.compile(r"(?:git\+)?(?:https?://|ssh://)?(?:[^@/\s]+@)?(?:www\.)?github\.com[/:]", re.I)


class ListError(Exception):
    pass


def normal(name):
    """One spelling per repository: 'https://GitHub.com/Owner/Repo.git' -> 'owner/repo'. None if it is no GitHub name."""
    if not isinstance(name, str):
        return None
    s = name.strip()
    bare = PREFIX.sub("", s, count=1)
    if bare == s and ("://" in s or "@" in s):
        return None  # some other site
    parts = re.split(r"[?#]", bare, maxsplit=1)[0].strip("/").split("/")
    if len(parts) < 2 or (bare == s and len(parts) > 3):
        return None  # three parts is the skills.sh form owner/repo/skill
    repo = re.sub(r"\.git$", "", parts[1], flags=re.I)
    slug = (parts[0] + "/" + repo).lower()
    return slug if SLUG.fullmatch(slug) and repo not in (".", "..") else None


def one_key(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ListError("the same key appears twice in one block")
    return d


def load_list(path, min_entries=KNOWN_SIZE):
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_BYTES + 1)
    except OSError as e:
        raise ListError("cannot be read: %s" % type(e).__name__) from e
    return parse_list(raw, min_entries)


def parse_list(raw, min_entries=KNOWN_SIZE):
    """Return ({name: entry}, double entries). Any doubt about the list raises ListError."""
    try:
        if len(raw) > MAX_BYTES:
            raise ListError("file is too large")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=one_key)
    except (ValueError, RecursionError) as e:
        raise ListError("cannot be read: %s" % type(e).__name__) from e
    rows = data.get("revoked") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ListError("has no 'revoked' list")
    if not rows:
        raise ListError("is empty")
    out, double = {}, 0
    for i, row in enumerate(rows, 1):
        name = normal(row.get("repo")) if isinstance(row, dict) else None
        if not name:
            raise ListError("entry %d has no readable repository name" % i)
        double += name in out
        out.setdefault(name, row)
    if len(out) < min_entries:
        raise ListError("has %d different repositories, expected at least %d" % (len(out), min_entries))
    return out, double


def check(names, revoked):
    """Return (hits, unreadable). Hits are (name as given, list entry)."""
    hits, unreadable = [], []
    for n in names:
        slug = normal(n)
        if slug is None:
            unreadable.append(n)
        elif slug in revoked:
            hits.append((n, revoked[slug]))
    return hits, unreadable


def show(text, limit=200):
    return re.sub(r"[^\x20-\x7e]", "?", str(text))[:limit]


def main(argv=None):
    p = argparse.ArgumentParser(description="Check repository names against a saved revoked-skills list.")
    p.add_argument("--list", required=True, help="saved revoked-skills.json")
    p.add_argument("--repos", help="text file, one repository per line; # starts a comment line")
    p.add_argument("--min-entries", type=int, default=KNOWN_SIZE)
    p.add_argument("repo", nargs="*")
    a = p.parse_args(argv)
    try:
        revoked, double = load_list(a.list, a.min_entries)
    except ListError as e:
        print("WARNING: revoked list %s. Nothing was checked. Do not download." % e, file=sys.stderr)
        return 3
    names = list(a.repo)
    if a.repos:
        try:
            with open(a.repos, encoding="utf-8-sig") as f:
                names += [x.strip() for x in f if x.strip() and not x.lstrip().startswith("#")]
        except (OSError, ValueError) as e:
            print("WARNING: names file cannot be read (%s). Do not download." % type(e).__name__, file=sys.stderr)
            return 2
    if not names:
        print("WARNING: no repository names given, so nothing was checked.", file=sys.stderr)
        return 2
    hits, unreadable = check(names, revoked)
    for n, row in hits:
        print("REVOKED %s | %s | %s | %s" % (show(n), show(row.get("date", "")), show(row.get("reason", "")), show(row.get("action", ""), 400)))
    for n in unreadable:
        print("NOT CHECKED %s (no GitHub owner/repo name)" % show(n))
    print("%d names, %d revoked, %d not checked; list: %d repositories, %d double entries"
          % (len(names), len(hits), len(unreadable), len(revoked), double))
    return 1 if hits else 2 if unreadable else 0


if __name__ == "__main__":
    sys.exit(main())
