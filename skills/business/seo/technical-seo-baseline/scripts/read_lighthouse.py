#!/usr/bin/env python3
"""Read saved Lighthouse JSON reports. Python 3 standard library only, no network.

Usage: python3 scripts/read_lighthouse.py run1.json run2.json run3.json [--json]
       python3 scripts/read_lighthouse.py --before b1.json b2.json b3.json --after a1.json a2.json a3.json [--json]

All numbers are lab values copied from the reports. A value that is not in a report is "unavailable".
Exit 0: read. Exit 2: bad file, a failed run, the same run twice, or runs that are not alike."""
import argparse
import json
import math
import re
import statistics
import sys
from urllib.parse import urldefrag

MAX_BYTES = 100_000_000
ENOUGH = 3
METRICS = [("LCP", "largest-contentful-paint", "ms"), ("CLS", "cumulative-layout-shift", ""),
           ("TBT", "total-blocking-time", "ms"), ("INP", "interaction-to-next-paint", "ms")]
PARTS = {"timeToFirstByte": "server answer (time to first byte)", "resourceLoadDelay": "late start of the image (load delay)",
         "resourceLoadDuration": "slow image download (load duration)",
         "elementRenderDelay": "late drawing (render delay)"}
OLD_PARTS = {"ttfb": "timeToFirstByte", "load delay": "resourceLoadDelay", "load time": "resourceLoadDuration",
             "render delay": "elementRenderDelay"}      # English labels of Lighthouse before version 13
ALIKE = ["requested URL", "final URL", "form factor", "screen", "throttling", "mode"]


class Bad(Exception):
    pass


def dig(node, *keys):
    for k in keys:
        node = node.get(k) if isinstance(node, dict) else None
    return node


def number(value):
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0
    return value if ok else None


def tidy(text, size=120):
    text = re.sub(r"[\x00-\x1f\x7f-\x9f  ‪-‮⁦-⁩]+", " ", str(text)).strip()
    return text if len(text) <= size else text[:size] + "..."


def rows(node):
    """Every table row inside an audit's details, whichever version wrote it."""
    for item in (node if isinstance(node, list) else dig(node, "items") or []):
        if isinstance(item, dict):
            if isinstance(item.get("items"), list):
                yield from rows(item)
            else:
                yield item


def lcp_parts(audits):
    parts, element = {}, None
    for audit in ("lcp-breakdown-insight", "lcp-phases-insight", "largest-contentful-paint-element"):
        for row in rows(dig(audits, audit, "details")):
            name = row.get("subpart") or row.get("phase")
            name = OLD_PARTS.get(str(name).lower(), name)
            value = number(row.get("duration", row.get("timing")))
            if name in PARTS and value is not None:
                parts[name] = value
            node = row if row.get("type") == "node" else row.get("node")
            if isinstance(node, dict) and element is None:
                element = node.get("selector") or node.get("snippet")
        if parts:
            break
    return parts, tidy(element) if element else None


def agent_checks(report, audits):
    """Count like the Lighthouse report does: leave out hidden, manual, not applicable and informative checks."""
    out = {}
    for cid, cat in (report.get("categories") or {}).items():
        if not isinstance(cat, dict) or not re.search(r"\bagent", "%s %s" % (cid, cat.get("title")), re.I):
            continue
        passed, failed, gaps = 0, [], []
        for ref in cat.get("auditRefs") or []:
            aid = dig(ref, "id")
            audit = audits.get(aid)
            if not isinstance(audit, dict):
                gaps.append(str(aid))
                continue
            if ref.get("group") == "hidden" or audit.get("scoreDisplayMode") in ("manual", "notApplicable", "informative"):
                continue
            score = number(audit.get("score"))
            if audit.get("scoreDisplayMode") != "error" and score is not None and score >= 0.9:
                passed += 1
            else:
                failed.append(str(aid))
        out[tidy(cat.get("title") or cid)] = {"passed": passed, "of": passed + len(failed), "failed": failed, "not_in_report": gaps}
    return out


def read(path):
    try:
        return read_report(path)
    except (TypeError, AttributeError, KeyError, ValueError) as e:
        raise Bad("%s: damaged Lighthouse report (%s)" % (path, e))


def read_report(path):
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise Bad("%s: larger than %d MB" % (path, MAX_BYTES // 1_000_000))
        report = json.loads(raw)
    except OSError as e:
        raise Bad("%s: cannot be read: %s" % (path, e.strerror))
    except (ValueError, RecursionError) as e:
        raise Bad("%s: not valid JSON: %s" % (path, e))
    if isinstance(dig(report, "lighthouseResult"), dict):      # answer of the PageSpeed Insights API
        report = report["lighthouseResult"]
    audits = dig(report, "audits")
    if not isinstance(audits, dict) or not report.get("lighthouseVersion"):
        raise Bad("%s: not a Lighthouse report" % path)
    failed = dig(report, "runtimeError", "code")
    if failed and failed != "NO_ERROR":
        raise Bad("%s: this Lighthouse run failed (%s), run it again" % (path, tidy(failed)))
    cfg = report.get("configSettings") if isinstance(report.get("configSettings"), dict) else {}
    metrics = {}
    for name, aid, _ in METRICS:
        audit = audits.get(aid)
        broken = dig(audit, "scoreDisplayMode") in ("error", "notApplicable")
        metrics[name] = None if broken else number(dig(audit, "numericValue"))
    final = report.get("finalDisplayedUrl") or report.get("finalUrl")
    screen, throttling = cfg.get("screenEmulation"), cfg.get("throttling")
    parts, element = lcp_parts(audits)
    if metrics["LCP"] is None:
        parts, element = {}, None
    return {"file": str(path), "lighthouse": tidy(report["lighthouseVersion"]), "time": report.get("fetchTime"),
            "metrics": metrics, "parts": parts, "element": element, "agent": agent_checks(report, audits),
            "setup": {
                "requested URL": urldefrag(str(report["requestedUrl"]))[0] if report.get("requestedUrl") else None,
                "final URL": urldefrag(str(final))[0] if final else None,
                "form factor": cfg.get("formFactor") or cfg.get("emulatedFormFactor"),
                "screen": None if not isinstance(screen, dict) else "off" if screen.get("disabled") else
                " ".join("%s=%s" % (k, screen.get(k)) for k in ("width", "height", "deviceScaleFactor")),
                "throttling": None if not cfg.get("throttlingMethod") else " ".join(
                    [str(cfg["throttlingMethod"])] + ["%s=%s" % (k, throttling[k]) for k in sorted(throttling or {})
                                                      if cfg["throttlingMethod"] != "provided"]),
                "mode": report.get("gatherMode") or "navigation"}}


def check_alike(runs):
    seen = {}
    for r in runs:
        if r["time"] and r["time"] in seen:
            raise Bad("%s and %s are the same run" % (seen[r["time"]], r["file"]))
        seen[r["time"]] = r["file"]
    if len(runs) < 2:
        return
    for key in ALIKE:
        values = {r["setup"][key] for r in runs}
        if None in values and key != "screen":
            raise Bad("not compared: %s is missing from %s" % (
                key, ", ".join(r["file"] for r in runs if r["setup"][key] is None)))
        if len(values) > 1:
            raise Bad("not compared, the runs are not alike: %s differs: %s" % (
                key, "; ".join("%s: %s" % (r["file"], tidy(r["setup"][key])) for r in runs)))


def spread(values, runs):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"median": statistics.median(values), "min": min(values), "max": max(values), "runs": len(values), "of": runs}


def summary(runs):
    out = {"runs": len(runs), "files": [r["file"] for r in runs], "setup": runs[0]["setup"],
           "lighthouse": sorted({r["lighthouse"] for r in runs}),
           "metrics": {name: spread([r["metrics"][name] for r in runs], len(runs)) for name, _, _ in METRICS}}
    used = [r["parts"] for r in runs if r["parts"]]
    out["lcp_parts"] = {p: spread([u.get(p) for u in used], len(runs)) for p in PARTS} if used else None
    known = {p: s for p, s in (out["lcp_parts"] or {}).items() if s}
    out["lcp_largest"] = max(known, key=lambda p: known[p]["median"]) if known and any(
        s["median"] for s in known.values()) else None
    out["lcp_largest_per_run"] = [max(u, key=u.get) if any(u.values()) else None for u in used]
    out["lcp_element"] = sorted({r["element"] for r in runs if r["element"]})
    out["agent"] = [{"file": r["file"], "checks": r["agent"]} for r in runs]
    return out


def show_value(v, unit):
    return "%.3f" % v if not unit else "%d %s" % (round(v), unit)


def show_spread(s, unit):
    if not s:
        return "unavailable"
    text = show_value(s["median"], unit)
    if s["runs"] > 1:
        text += " (range %s to %s)" % (show_value(s["min"], unit), show_value(s["max"], unit))
    if s["runs"] < s["of"]:
        text += ", unavailable in %d of %d runs" % (s["of"] - s["runs"], s["of"])
    return text


def show(s, title):
    print("## %s: %d run%s, Lighthouse %s" % (title, s["runs"], "" if s["runs"] == 1 else "s", ", ".join(s["lighthouse"])))
    for key in ALIKE:
        print("%s: %s" % (key, tidy(s["setup"][key] or "not recorded", 300)))
    if s["runs"] < ENOUGH:
        print("NOTE: fewer than %d runs. One run can be far off, so do not decide on this." % ENOUGH)
    if len(s["lighthouse"]) > 1:
        print("NOTE: different Lighthouse versions, which can move the numbers by itself.")
    print("\nLab values, median of the runs (not what real visitors get):")
    for name, _, unit in METRICS:
        print("%s: %s" % (name, show_spread(s["metrics"][name], unit)))
    if s["metrics"]["INP"] is None:
        print("     (normal for a page load without a click; TBT only hints at it)")
    if not s["lcp_largest"]:
        print("\nLargest cause of LCP: unavailable")
    else:
        print("\nLargest cause of LCP: %s" % PARTS[s["lcp_largest"]])
        for p, label in PARTS.items():
            part = s["lcp_parts"][p]
            print("  %s: %s" % (label, show_spread(part, "ms") if part else "not in the report (normal when the element is text)"))
        if len(set(s["lcp_largest_per_run"])) > 1:
            print("NOTE: the largest part is not the same in every run: " + ", ".join(
                PARTS.get(p, "unavailable") for p in s["lcp_largest_per_run"]))
        if len(s["lcp_element"]) > 1:
            print("NOTE: the main element is not the same in every run.")
        for e in s["lcp_element"]:
            print("  element: " + e)
        if "simulate" in str(s["setup"]["throttling"]):
            print("  (the parts come from the real load, the LCP above is calculated for a slow phone: they do not add up)")
    print("\nAgent-readiness checks:")
    if not any(a["checks"] for a in s["agent"]):
        print("unavailable")
    for a in s["agent"]:
        for name, c in a["checks"].items():
            text = "%d of %d passed" % (c["passed"], c["of"]) if c["of"] else "unavailable, no check applied"
            print("%s, %s: %s" % (tidy(a["file"], 300), name, text))
            for label, items in (("failed", c["failed"]), ("not in the report", c["not_in_report"])):
                if items:
                    print("  %s: %s" % (label, ", ".join(tidy(i) for i in items)))


def change(before, after):
    if not before or not after:
        return {"change": None, "verdict": "unavailable"}
    diff = after["median"] - before["median"]
    if min(before["runs"], after["runs"]) < ENOUGH:
        verdict = "too few runs to judge"
    elif after["max"] < before["min"]:
        verdict = "lower in every run"
    elif after["min"] > before["max"]:
        verdict = "higher in every run"
    else:
        verdict = "no clear change, the ranges overlap"
    return {"change": diff, "verdict": verdict}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read saved Lighthouse JSON reports (no network).")
    ap.add_argument("report", nargs="*")
    ap.add_argument("--before", nargs="+", metavar="REPORT")
    ap.add_argument("--after", nargs="+", metavar="REPORT")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    if bool(args.before) != bool(args.after) or bool(args.report) == bool(args.before):
        ap.error("give reports, or --before and --after together")
    try:
        if args.report:
            runs = [read(p) for p in args.report]
            check_alike(runs)
            out = summary(runs)
        else:
            old, new = [read(p) for p in args.before], [read(p) for p in args.after]
            check_alike(old + new)
            out = {"before": summary(old), "after": summary(new)}
            same_tool = out["before"]["lighthouse"] == out["after"]["lighthouse"] and len(out["after"]["lighthouse"]) == 1
            out["same_lighthouse_version"] = same_tool
            out["change"] = {name: change(out["before"]["metrics"][name], out["after"]["metrics"][name])
                             for name, _, _ in METRICS}
    except Bad as e:
        print("FAIL: " + tidy(e, 1000), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif args.report:
        show(out, "Lighthouse")
    else:
        show(out["before"], "Before")
        print()
        show(out["after"], "After")
        print("\n## Change of the median")
        for name, _, unit in METRICS:
            c = out["change"][name]
            print("%s: %s" % (name, "unavailable" if c["change"] is None else "%s%s, %s" % (
                "+" if c["change"] > 0 else "-" if c["change"] < 0 else "", show_value(abs(c["change"]), unit), c["verdict"])))
        if not out["same_lighthouse_version"]:
            print("NOTE: the Lighthouse version changed, which can move the numbers by itself.")
        print("Lab values only. Nothing here says that real visitors got a faster page.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
