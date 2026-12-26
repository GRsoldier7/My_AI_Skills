#!/usr/bin/env python3
"""Reject templated, batched or stock-phrase messages. Body text files in, PASS/FAIL out."""
import re, sys
from itertools import combinations
STOCK = ["i hope this finds you", "hope this email finds", "i noticed that your", "your site says", "your website says",
 "idea for your firm", "idea for your business", "i would build", "i'd love to", "quick question", "reaching out",
 "touch base", "circle back", "routine office work", "streamline", "leverage", "pain point", "save you time",
 "20 minutes to talk", "15 minutes to talk", "just following up", "bumping this", "game-changer", "unlock"]
MAX, SHARED, COLD_WORDS = 5, 0.20, 90
def body(t):
    t = re.split(r"\n(?:--|this is a sales email)", t, flags=re.I)[0]
    return re.sub(r"[ \t]+", " ", t.replace("\u2019", "'")).strip()
def grams(t, n=4):
    w = re.findall(r"[a-z0-9'$]+", t.lower())
    return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}
def main(a):
    known = "--known" in a; files = [x for x in a if x != "--known"]
    if not files: print("usage: check_messages.py [--known] draft1.txt ..."); return 2
    d = {f: body(open(f, encoding="utf-8").read()) for f in files}; bad = []
    if len(d) > MAX: bad.append(f"{len(d)} drafts in one round, the limit is {MAX}")
    for f, t in d.items():
        if not t: bad.append(f"{f}: empty"); continue
        hit = [s for s in STOCK if s in t.lower()]
        if hit: bad.append(f"{f}: stock lines {hit}")
        n = len(t.split())
        if not known and n > COLD_WORDS: bad.append(f"{f}: {n} words, the limit for someone new is {COLD_WORDS}")
    g = {f: grams(t) for f, t in d.items()}
    for x, y in combinations(d, 2):
        m = min(len(g[x]), len(g[y]))
        if m and len(g[x] & g[y]) / m > SHARED:
            bad.append(f"{x} and {y}: {100*len(g[x]&g[y])/m:.0f}% shared wording, this is a template")
    for b in bad[:40]: print("FAIL", b)
    if len(bad) > 40: print(f"FAIL ... and {len(bad)-40} more")
    if not bad: print("PASS: no template found. Quality still needs the blind reader.")
    return 1 if bad else 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
