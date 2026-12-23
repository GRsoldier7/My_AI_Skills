#!/usr/bin/env python3
"""Who used the OpenCode Go plan: points (percent of the month) by bot folder and model. Read-only.

Usage: python3 go_usage.py --db opencode.db --calls calls.jsonl --since 2026-01-31T00:00:00Z [--plan go-plus] [--meter-from 53 --meter-to 80]
Counts OpenCode's session log (chats and their sub-agents) and the router helper's calls.jsonl.
points = list-price cost / the model's monthly allowance in USD * 100
"""
import argparse, collections, datetime, json, os, sqlite3, sys, urllib.request

A = argparse.ArgumentParser()
A.add_argument("--since", required=True, help="ISO time with zone")
A.add_argument("--until", help="ISO time with zone")
A.add_argument("--plan", default="go-plus")
A.add_argument("--db", required=True, help="OpenCode session database (opencode.db)")
A.add_argument("--calls", required=True, help="the router helper's calls.jsonl")
A.add_argument("--meter-from", type=float)
A.add_argument("--meter-to", type=float)
a = A.parse_args()


def ts(s):
    d = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if d.tzinfo is None:
        sys.exit("give the time a zone, for example Z or -06:00")
    return d.timestamp()


lo, hi = ts(a.since), ts(a.until) if a.until else float("inf")
req = urllib.request.Request("https://opencode.ai/inference/go/v1/models", headers={"User-Agent": "generic-client/1.0"})
models = {m["id"]: m for m in json.load(urllib.request.urlopen(req, timeout=30))["data"]}
pts, n, unpriced = collections.Counter(), collections.Counter(), collections.Counter()


def add(who, mid, fresh, cached, out):
    m = models.get(mid)
    try:
        c, cap = m["cost"]["text"], m["go"]["monthly_usage"][a.plan]
        p_in = c["input"]["price"]
        usd = (fresh * p_in + cached * c["input"].get("cache", {}).get("read", p_in) + out * c["output"]["price"]) / 1e6
    except (KeyError, TypeError):
        unpriced[mid] += 1
        return
    pts[who, mid] += usd / cap * 100
    n[who, mid] += 1


db = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
q = """select m.time_created, m.data, s.directory from session_message m
       join session_v2 s on s.id = m.session_id where m.type = 'assistant' and m.time_created >= ?"""
for t, data, folder in db.execute(q, (lo * 1000,)):
    d = json.loads(data)
    mo, k = d.get("model") or {}, d.get("tokens")
    if t / 1000 > hi or mo.get("providerID") != "opencode-go" or not k:
        continue
    ca = k.get("cache") or {}
    add("chat " + os.path.basename(folder or "?"), mo["id"], (k.get("input") or 0) + (ca.get("write") or 0),
        ca.get("read") or 0, (k.get("output") or 0) + (k.get("reasoning") or 0))
for line in open(a.calls):
    r = json.loads(line) if line.strip() else {}
    if r.get("sub") == "go" and lo <= ts(r["ts"]) <= hi:
        add("helper " + str(r.get("bot")), r["model"].split("/", 1)[1], r.get("tokens_in") or 0, 0, r.get("tokens_out") or 0)

for k, v in pts.most_common():
    print(f"{v:7.2f}  {n[k]:5d} calls  {k[1]:22s} {k[0]}")
total = sum(pts.values())
print(f"{total:7.2f}  total points")
if a.meter_from is not None and a.meter_to is not None:
    moved = a.meter_to - a.meter_from
    print(f"{moved:7.2f}  meter moved; not explained: {moved - total:.2f}")
if unpriced:
    print("no price or allowance found, not counted:", dict(unpriced))
