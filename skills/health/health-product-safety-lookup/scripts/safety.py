#!/usr/bin/env python3
"""Free official safety lookups for a health answer. No key, no login, read only.

Sends only the product or ingredient words you type. It refuses anything that looks
personal. "No match" is not proof of safety, and the tool says so.

Usage: python3 -I safety.py recall|shortage|reports WORDS [--kind all|drug|food|device] [--limit N]
"""
import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TODAY = dt.date.today().isoformat()
API = "https://api.fda.gov/"
KINDS = {"drug": "drug/enforcement", "food": "food/enforcement", "device": "device/recall"}
PAGE = {"drug": "https://www.accessdata.fda.gov/scripts/ires/", "food": "https://www.accessdata.fda.gov/scripts/ires/",
        "device": "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfres/res.cfm"}


class LookupFailed(Exception):
    pass


class Refused(Exception):
    pass


def guard(words):
    w = " ".join(words.split())
    if not re.fullmatch(r"[A-Za-z0-9 .'+&/-]{2,80}", w):
        raise Refused("use 2 to 80 plain letters, digits and spaces")
    if len(w.split()) > 8:
        raise Refused("more than 8 words: name the product only")
    if re.search(r"\d{3}[-. ]\d{3}[-. ]\d{4}|\b\d{1,4}[/-]\d{1,2}[/-]\d{2,4}\b", w):
        raise Refused("this looks like a phone number or a date")
    if re.search(r"\b\d+(\.\d+)?\s?(mg|mcg|g|kg|lbs?|iu|ml|mmhg)\b", w, re.I):
        raise Refused("leave amounts out: name the product only")
    if re.search(r"\b(i|my|me|mine|dad|mom|wife|husband|son|daughter|patient|years? old)\b", w, re.I):
        raise Refused("personal words: name the product only")
    return w


def fetch(path, params):
    """Returns the record, or None when the service says there is no match."""
    url = API + path + ".json?" + urllib.parse.urlencode(params, safe='":+')
    req = urllib.request.Request(url, headers={"User-Agent": "health-lookup/1.0", "Accept": "application/json"})
    for last in (False, True):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read(20_000_000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None if b"NOT_FOUND" in e.read(2000) else _fail("the service answered 404")
            if last or e.code not in (429, 500, 502, 503):
                _fail("the service answered %d" % e.code)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if last:
                _fail("no connection (%s)" % type(e).__name__)
        except ValueError:
            _fail("the service sent something that is not data")
        time.sleep(2)


def _fail(why):
    raise LookupFailed(why)


def clean(t, n=300):
    t = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", str(t or ""))).strip()
    return t if len(t) <= n else t[:n].rstrip() + " [cut]"


def day(s):
    s = str(s or "")
    return "%s-%s-%s" % (s[:4], s[4:6], s[6:8]) if re.fullmatch(r"\d{8}", s) else (s[:10] or "date not given")


def query(field, words):
    return " AND ".join('%s:"%s"' % (field, w) for w in words.split())


def recall(words, kind, limit):
    out, failed = [], []
    for k in (KINDS if kind == "all" else [kind]):
        dated = "event_date_initiated" if k == "device" else "recall_initiation_date"
        try:
            d = fetch(KINDS[k], {"search": query("product_description", words), "sort": dated + ":desc", "limit": limit})
        except LookupFailed as e:
            failed.append(k)
            out.append("%s recalls: NOT CHECKED, %s" % (k, e))
            continue
        rows = d["results"] if d else []
        total = d["meta"]["results"]["total"] if d else 0
        upto = " (data up to %s)" % d["meta"].get("last_updated", "?") if d else ""
        out.append("%s recalls naming '%s': %d%s, checked %s" % (k, words, total, upto, TODAY))
        for r in rows:
            out += ["- %s | %s | %s" % (day(r.get(dated)), r.get("classification") or "class not in this record", r.get("status") or r.get("recall_status") or "status not given"),
                    "  product: " + clean(r.get("product_description")),
                    "  why: " + clean(r.get("reason_for_recall")),
                    "  lots: " + clean(r.get("code_info"), 200),
                    "  recall number: %s, look it up at %s" % (r.get("recall_number") or r.get("product_res_number") or "none", PAGE[k])]
    out.append("Match the exact name and lot on the pack. No match is NOT proof that a product is safe: warnings about hidden drugs sit on FDA pages that this search does not cover, and most tainted products are never recalled.")
    return out, bool(failed)


def shortage(words, limit):
    d = fetch("drug/shortages", {"search": query("generic_name", words), "limit": limit})
    if not d:
        return ["FDA shortage list, '%s': no entry, checked %s. A local pharmacy can still be out: call it." % (words, TODAY)], False
    out = ["FDA shortage list, '%s': %d entries, checked %s" % (words, d["meta"]["results"]["total"], TODAY)]
    for r in d["results"]:
        out.append("- %s | %s | %s | updated %s" % (clean(r.get("generic_name"), 80), clean(r.get("company_name"), 60), clean(r.get("status"), 40), clean(r.get("update_date"), 20)))
        out.append("  %s %s" % (clean(r.get("presentation"), 160), clean(r.get("shortage_reason"), 120)))
    out.append("Never skip, split or stretch a prescribed medicine because of a shortage: ask the pharmacist or prescriber.")
    return out, False


def reports(words, limit):
    q = query("products.name_brand", words)
    d = fetch("food/event", {"search": q, "limit": 1})
    if not d:
        return ["Reports to FDA naming '%s' as a food, supplement or cosmetic: none found, checked %s. Few problems are ever reported, so this proves nothing." % (words, TODAY)], False
    c = fetch("food/event", {"search": q, "count": "reactions.exact", "limit": limit})
    out = ["Reports to FDA naming '%s': %d (data up to %s), checked %s" % (words, d["meta"]["results"]["total"], d["meta"].get("last_updated", "?"), TODAY)]
    out += ["- %s: %d" % (r["term"].lower(), r["count"]) for r in (c or {}).get("results", [])]
    out.append("Reports are not proof of cause and cannot give a rate. Never turn these counts into a risk. Source: https://open.fda.gov/apis/food/event/")
    return out, False


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("what", choices=["recall", "shortage", "reports"])
    p.add_argument("words", nargs="+")
    p.add_argument("--kind", choices=["all", *KINDS], default="all")
    p.add_argument("--limit", type=int, default=4, choices=range(1, 11), metavar="1..10")
    a = p.parse_args(argv)
    try:
        w = guard(" ".join(a.words))
        out, partial = recall(w, a.kind, a.limit) if a.what == "recall" else shortage(w, a.limit) if a.what == "shortage" else reports(w, a.limit)
    except Refused as e:
        print("REFUSED: %s. Nothing was sent." % e)
        return 2
    except LookupFailed as e:
        print("LOOKUP FAILED: %s. Say it could not be checked today and state no fact from it." % e)
        return 1
    print("\n".join(out))
    return 1 if partial else 0


if __name__ == "__main__":
    sys.exit(main())
