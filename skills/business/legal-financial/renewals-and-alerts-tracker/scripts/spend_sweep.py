#!/usr/bin/env python3
"""Monthly spend sweep over a renewals register (stdlib only, read-only).

Input: JSON list of rows {name, vendor, monthly_cost, annual_cost, seats_used,
seats_paid, category, last_used, renewal_date, auto_renew, source}.
Output: JSON findings. Never invents numbers: a missing field becomes a
VERIFY finding, not a guess.
"""
import json, sys
from datetime import date


def monthly(r):
    if r.get("monthly_cost") is not None:
        return float(r["monthly_cost"])
    if r.get("annual_cost") is not None:
        return float(r["annual_cost"]) / 12.0
    return None


def sweep(rows, prev_total=None, today=None):
    today = today or date.fromisoformat(date.today().isoformat())
    f = []
    total = 0.0
    counted = 0
    for r in rows:
        m = monthly(r)
        if m is None:
            f.append({"kind": "verify", "item": r.get("name"), "why": "no cost on file"})
        else:
            total += m
            counted += 1
        if r.get("seats_paid") and r.get("seats_used") is not None:
            if r["seats_used"] < r["seats_paid"]:
                f.append({"kind": "unused_seats", "item": r["name"], "paid": r["seats_paid"],
                          "used": r["seats_used"], "monthly": m})
        if r.get("auto_renew") is None:
            f.append({"kind": "verify", "item": r["name"], "why": "auto-renew unknown"})
    names = {}
    for r in rows:
        if r.get("category"):
            names.setdefault(r["category"], []).append(r["name"])
    for cat, items in names.items():
        if len(items) > 1:
            f.append({"kind": "possible_duplicate", "category": cat, "items": items})
    out = {"month": today.strftime("%Y-%m"), "monthly_total": round(total, 2), "rows_costed": counted,
           "rows_total": len(rows), "findings": f}
    if prev_total is not None and counted:
        d = total - prev_total
        out["mom_delta"] = round(d, 2)
        out["mom_pct"] = round(100.0 * d / prev_total, 1) if prev_total else None
        if abs(d) >= max(25.0, 0.05 * prev_total):
            f.insert(0, {"kind": "mom_delta", "delta": round(d, 2), "prev": prev_total})
    return out


if __name__ == "__main__":
    p = json.load(open(sys.argv[1]))
    prev = float(sys.argv[2]) if len(sys.argv) > 2 else None
    print(json.dumps(sweep(p, prev), indent=2))
