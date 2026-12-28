#!/usr/bin/env python3
"""
secret-shapes.py — Block text that has the shape of a secret, real or made up.

A public scanner cannot tell a practice password in a test from a real one, so
this check does not try to. It reports every value that looks like:
  * a key with a known prefix (API keys, access tokens, signed web tokens)
  * a private key block
  * a login inside a link (scheme://user:<value>@host)
  * a password or token given to a command (curl -u, sshpass -p, --password ...)
  * a value assigned to a name such as password, secret, token or api_key
Text packed as base64 inside a file is unpacked and checked too.

It never prints a value: only the file, the line, the kind and the length.
There is no allow list. Fix the text instead:
  * in docs, write a placeholder (<password>) or a variable ($API_KEY)
  * in tests, build the practice value at run time from two pieces

A value made only of x, X, *, ., - or _ is a visible placeholder and passes.

Stdlib only — no pip install required (works on /usr/bin/python3 3.10+).

Exit codes:
  0  — nothing found
  1  — one or more finds
  2  — usage error, or the check could not run

Usage:
  python3 scripts/secret-shapes.py            # the whole checkout
  python3 scripts/secret-shapes.py PATH       # one folder
  python3 scripts/secret-shapes.py --self-test
"""
from __future__ import annotations

import base64
import collections
import gzip
import io
import math
import re
import sys
import tarfile
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent  # repo root wherever the clone lives


def entropy(s: str) -> float:
    return -sum(v / len(s) * math.log2(v / len(s)) for v in collections.Counter(s).values()) if s else 0.0


KNOWN = re.compile(
    r"(?<![A-Za-z0-9])(?:sk-(?:ant|or|proj)-[\w-]{8,}|sk-[A-Za-z0-9]{20,}|(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{16,}"
    r"|github_pat_\w{16,}|A[KS]IA[0-9A-Z]{16}|AIza[\w-]{30,}|GOCSPX-[\w-]{10,}|ya29\.[\w-]{20,}"
    r"|xox[abeprs]-[\w-]{10,}|tskey-[a-z]+-[\w-]{6,}|\d{6,10}:AA[\w-]{30,}|[srp]k_(?:live|test)_\w{8,}"
    r"|whsec_\w{10,}|fc-[0-9a-f]{20,}|(?:hf|npm|dop_v1|re|vck)_[A-Za-z0-9]{24,}|glpat-[\w-]{15,}"
    r"|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{5,})"
)
PEM = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s*[A-Za-z0-9+/=\s]{40,}")
URL = re.compile(r"""[a-z][a-z0-9+]*://[^\s/:@"'<>$\{%]+:([^\s/@"'<>$\{%]{3,})@""")
CLI = re.compile(
    r"""(?:curl\b[^\n|;]*?\s(?:-u|--user)[ =]?["']?[^\s"':$]+:([^\s"'$]{3,})"""
    r"""|sshpass\s+-p\s*["']?([^\s"'$]{3,})"""
    r"""|\s--(?:password|passwd|pass|token|auth-token|api-key|secret)[ =]["']?([A-Za-z0-9][^\s"'`,;)<>$\\]{5,}))"""
)
NAME = r"(?i:(?:passw(?:or)?d|passphrase|pwd|passcode|secret|token|api[_-]?key|bearer|credential)[\w-]*)"
ASSIGN = re.compile(NAME + r"""["']?\s*(?:=|:)\s*["'`]?([^\s"'`,;&)<>{}$\[(\\]{6,})""")
SECRET_NAME = re.compile(r"""\bSECRET_\w+=["']([^"'$\n]{8,})["']""")


def is_placeholder(value: str) -> bool:
    return not re.search(r"[^x*.\-_X]", value)


def finds(text: str) -> set[tuple[str, str, int]]:
    """Return (kind, value, offset) for every secret-shaped value in the text."""
    out: set[tuple[str, str, int]] = set()

    def add(kind: str, match: re.Match, group: int = 0) -> None:
        value = match.group(group)
        if value and not is_placeholder(value):
            out.add((kind, value, match.start(group)))

    for m in KNOWN.finditer(text):
        add("known key shape", m)
    for m in PEM.finditer(text):
        add("private key", m)
    for m in URL.finditer(text):
        add("login in a link", m, 1)
    for m in CLI.finditer(text):
        group = next(i for i, x in enumerate(m.groups(), 1) if x)
        if re.search(r"\d|[A-Z]", m.group(group)):
            add("password in a command", m, group)
    for m in SECRET_NAME.finditer(text):
        add("named secret", m, 1)
    for m in ASSIGN.finditer(text):
        v = m.group(1)
        if re.search(r"\d", v) and re.search("[A-Za-z]", v) and entropy(v) >= 2.5 and "/" not in v[:1] and not v.startswith("http"):
            add("named secret", m, 1)
    return out


def unpack(text: str):
    """Yield text hidden in base64 blocks (plain, gzip or tar), so a bundled script is checked too."""
    current: list[str] = []
    blocks: list[str] = []
    for line in text.splitlines() + [""]:
        s = line.strip()
        if re.fullmatch(r"[A-Za-z0-9+/]{40,}={0,2}", s) or (current and re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", s)):
            current.append(s)
        else:
            if current and len("".join(current)) >= 120:
                blocks.append("".join(current))
            current = []
    for s in blocks:
        try:
            raw = base64.b64decode(s + "=" * (-len(s) % 4))
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
        except Exception:
            continue
        try:
            tar = tarfile.open(fileobj=io.BytesIO(raw))
            parts = [tar.extractfile(x).read() for x in tar if x.isfile()]
        except Exception:
            parts = [raw]
        for part in parts:
            try:
                yield part.decode()
            except UnicodeDecodeError:
                pass


def scan(root: Path) -> list[tuple[str, int, str, int]]:
    """Return (path, line, kind, length) for every find under root. Line 0 means inside a packed block."""
    hits: set[tuple[str, int, str, int]] = set()
    for f in sorted(root.rglob("*")):
        if f.is_symlink() or not f.is_file() or ".git" in f.relative_to(root).parts:
            continue
        try:
            text = f.read_bytes().decode()
        except UnicodeDecodeError:
            continue
        rel = f.relative_to(root).as_posix()
        for kind, value, at in finds(text):
            hits.add((rel, text.count("\n", 0, at) + 1, kind, len(value)))
        for inner in unpack(text):
            for kind, value, _ in finds(inner):
                hits.add((rel, 0, kind + " inside a packed block", len(value)))
    return sorted(hits)


def self_test() -> int:
    """Every kind must be found, and plain text must pass. Practice values are built here, at run time."""
    a, b = "Tr0ub", "4dor9Zq"
    made_up = a + b
    cases = {
        "known key shape": "key " + "sk" + "-ant-" + made_up + made_up,
        "private key": "-----BEGIN " + "PRIVATE KEY-----\n" + "QUJD" * 12,
        "login in a link": "https://bob:" + made_up + "@example.com/x",
        "password in a command": "curl " + "-u bob:" + made_up + " https://example.com",
        "named secret": "DB_PASS" + "WORD=" + made_up,
    }
    failed = 0
    for kind, text in cases.items():
        kinds = {k for k, _, _ in finds(text)}
        ok = kind in kinds
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  finds: {kind}")
    packed = base64.b64encode(("x" * 120 + "\n" + cases["named secret"]).encode()).decode()
    ok = any(finds(u) for u in unpack(packed))
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  finds: a value inside a packed block")
    for label, text in {
        "a placeholder": "https://user:<password>@example.com and -e API_KEY=$API_KEY",
        "x's": "password: xxxxxxxxxxxx",
        "plain prose": "Rotate the token every 90 days and keep the password in the vault.",
    }.items():
        ok = not finds(text)
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  passes: {label}")
    print("SELF-TEST FAILED" if failed else "SELF-TEST PASSED")
    return 2 if failed else 0


def main(argv: list[str]) -> int:
    if len(argv) > 2 or (len(argv) == 2 and argv[1] in ("-h", "--help")):
        print(__doc__)
        return 0 if len(argv) == 2 else 2
    if len(argv) == 2 and argv[1] == "--self-test":
        return self_test()
    root = Path(argv[1]).resolve() if len(argv) == 2 else REPO_DIR
    if not root.is_dir():
        print(f"CANNOT CHECK: no such folder: {root}")
        return 2
    hits = scan(root)
    for rel, line, kind, length in hits:
        print(f"FOUND {kind}: {rel}:{line} ({length} characters)")
    if hits:
        print(f"BLOCKED: {len(hits)} secret-shaped values. Replace each with a placeholder, or build it at run time in tests.")
        return 1
    print("CLEAN: 0 secret-shaped values")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as exc:  # a check that cannot run must not pass
        print(f"CANNOT CHECK: {type(exc).__name__}")
        sys.exit(2)
