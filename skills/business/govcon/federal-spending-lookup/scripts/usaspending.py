#!/usr/bin/env python3
"""Read-only lookups in the public USAspending.gov service. No key. Standard library only.

Prints JSON: the question asked, the date of the data, how complete the answer is, the rows.
Exit codes: 0 ok, 2 wrong input, 3 the service refused the question, 4 the service did not answer.
"""
from __future__ import annotations

import argparse
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from urllib.parse import quote

BASE = "https://api.usaspending.gov/api/v2/"
TYPES = {
    "contracts": ["A", "B", "C", "D"],
    "idvs": ["IDV_A", "IDV_B", "IDV_B_A", "IDV_B_B", "IDV_B_C", "IDV_C", "IDV_D", "IDV_E"],
    "grants": ["02", "03", "04", "05"],
}
SMALL = ["SBA", "SBP", "8A", "8AN", "HZC", "HZS", "SDVOSBC", "SDVOSBS", "WOSB", "WOSBSS",
         "EDWOSB", "EDWOSBSS", "VSA", "VSS", "HS3"]
GROUPS = ["recipient", "awarding_agency", "awarding_subagency", "funding_agency",
          "funding_subagency", "naics", "psc", "state_territory"]
AWARD_ID = re.compile(r"(CONT_AWD|CONT_IDV|ASST_NON|ASST_AGG)_[A-Za-z0-9 _.\-/]+")
PAUSE = 0.4


class ServiceError(Exception):
    def __init__(self, text, code):
        super().__init__(text)
        self.code = code


def call(path, body=None, tries=3, timeout=90):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json", "User-Agent": "spending-lookup/1.0"}
    if data:
        headers["Content-Type"] = "application/json"
    last = ""
    for n in range(tries):
        time.sleep(PAUSE if n == 0 else 3 * 2 ** n)
        try:
            req = urllib.request.Request(BASE + path, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                detail = e.read(600).decode("utf-8", "replace")
            except (OSError, http.client.HTTPException):
                detail = "no reason given"
            if e.code not in (429, 500, 502, 503, 504):
                raise ServiceError(f"the service refused the question ({e.code}): {detail}", 3)
            last = f"HTTP {e.code}"
        except (OSError, http.client.HTTPException, ValueError) as e:  # also a reply that is cut off
            last = str(e) or type(e).__name__
    raise ServiceError(f"no answer after {tries} tries ({last}). This is not 'no results'.", 4)


def a_date(text):
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a date like 2026-10-01")


def build_filters(a, kind=None):
    f = {}
    if kind:
        f["award_type_codes"] = TYPES[kind]
    if a.keyword:
        short = [k for k in a.keyword if len(k) < 3]
        if short:
            raise ValueError(f"keywords need 3 letters or more: {short}")
        f["keywords"] = a.keyword
    if a.naics:
        if any(not re.fullmatch(r"\d{2,6}", n) for n in a.naics):
            raise ValueError("a NAICS code has 2 to 6 digits")
        f["naics_codes"] = a.naics
    if a.psc:
        f["psc_codes"] = [p.upper() for p in a.psc]
    if a.agency or a.subagency:
        one = {"type": "awarding", "tier": "subtier" if a.subagency else "toptier",
               "name": a.subagency or a.agency}
        if a.subagency and a.agency:
            one["toptier_name"] = a.agency
        f["agencies"] = [one]
    if a.recipient:
        f["recipient_search_text"] = a.recipient
    if a.state:
        f["place_of_performance_locations"] = [{"country": "USA", "state": a.state.upper()}]
    if a.set_aside:
        codes = []
        for c in a.set_aside:
            codes += SMALL if c.lower() == "any-small" else [c.upper()]
        f["set_aside_type_codes"] = codes
    if a.min or a.max:
        one = {}
        if a.min:
            one["lower_bound"] = a.min
        if a.max:
            one["upper_bound"] = a.max
        f["award_amounts"] = [one]
    if a.since or a.until:
        f["time_period"] = [{"start_date": a.since or "2007-10-01",
                             "end_date": a.until or date.today().isoformat()}]
        if f["time_period"][0]["start_date"] > f["time_period"][0]["end_date"]:
            raise ValueError("--since is after --until")
    if not set(f) - {"award_type_codes"}:
        raise ValueError("give at least one filter, such as --naics, --agency or --keyword")
    return f


def fields_for(kind):
    base = ["Award ID", "Recipient Name", "Recipient UEI", "Description", "Award Amount",
            "Awarding Agency", "Awarding Sub Agency", "Start Date", "generated_internal_id"]
    if kind == "contracts":
        return base + ["End Date", "NAICS", "PSC"]
    if kind == "idvs":
        return base + ["Last Date to Order", "NAICS", "PSC"]
    return base + ["End Date"]


def tidy(row):
    out = {k: v for k, v in row.items() if k not in ("internal_id", "agency_slug", "awarding_agency_id")}
    for k in ("NAICS", "PSC"):
        if isinstance(out.get(k), dict):
            out[k] = " ".join(str(x) for x in (out[k].get("code"), out[k].get("description")) if x)
    link = out.get("generated_internal_id")
    if link:
        out["Link"] = "https://www.usaspending.gov/award/" + quote(link, safe="")
    return out


def total(filters, kind, notes):
    try:
        return call("search/spending_by_award_count/", {"filters": filters}, tries=1,
                    timeout=45)["results"].get(kind)
    except ServiceError:
        notes.append("The total count did not come back. Do not say how many awards there are.")
        return None


def search_page(filters, fields, sort, order, page, limit):
    return call("search/spending_by_award/", {
        "subawards": False, "limit": limit, "page": page, "sort": sort, "order": order,
        "filters": filters, "fields": fields})


def search(a):
    f, notes, fields, rows, page, more = build_filters(a, a.type), [], fields_for(a.type), [], 1, True
    by = "Last Date to Order" if a.type == "idvs" and a.sort == "End Date" else a.sort
    while more and len(rows) < a.limit:
        got = search_page(f, fields, by, "asc" if a.ascending else "desc", page, min(100, a.limit))
        rows += got["results"]
        more, page = got["page_metadata"]["hasNext"], page + 1
    more = more or len(rows) > a.limit
    rows = rows[:a.limit]
    notes.append("Award Amount is the total obligated over the whole life of the award, "
                 "not only in the dates you asked for.")
    empty = [k for k in fields if rows and all(r.get(k) is None for r in rows)]
    if empty:
        notes.append(f"Empty in every row: {empty}. Treat these as unknown.")
    return f, {"total_awards": total(f, a.type, notes) if not a.no_count else None,
               "shown": len(rows), "more_exist": more,
               "rows": [tidy(r) for r in rows]}, notes


def expiring(a):
    """Contracts whose end date falls in a window, newest end date first."""
    if a.ends_from > a.ends_to:
        raise ValueError("--ends-from is after --ends-to")
    f, rows, page, done, seen = build_filters(a, "contracts"), [], 1, False, 0
    while not done and page <= a.max_pages:
        got = search_page(f, fields_for("contracts"), "End Date", "desc", page, 100)
        for r in got["results"]:
            seen += 1
            end = r.get("End Date")
            if end and a.ends_from <= end <= a.ends_to:
                rows.append(tidy(r))
            if end and end < a.ends_from:
                done = True
        done, page = done or not got["page_metadata"]["hasNext"], page + 1
    rows.sort(key=lambda r: r["End Date"])
    notes = ["End Date is the current end date. Options can move it: open the award and compare "
             "potential_end.", "An ending contract is a lead, not proof of a new competition."]
    if not done:
        notes.insert(0, f"INCOMPLETE: stopped after {seen} awards. Narrow the filters or raise --max-pages.")
    return f, {"complete": done, "checked": seen, "shown": len(rows), "rows": rows}, notes


def award(a):
    aid = " ".join(a.id.split())
    if AWARD_ID.fullmatch(aid.upper()) and not AWARD_ID.fullmatch(aid):
        aid = aid.upper()
    if not AWARD_ID.fullmatch(aid):
        hits, more, plain = [], False, re.sub(r"[\s-]", "", aid).upper()
        for kind in TYPES:
            got = search_page({"award_type_codes": TYPES[kind], "award_ids": sorted({aid, aid.upper(), aid.upper().replace(" ", ""), plain})},
                              ["Award ID", "Recipient Name", "Awarding Sub Agency",
                               "Award Amount", "generated_internal_id"], "Award Amount", "desc", 1, 100)
            more = more or got["page_metadata"]["hasNext"]
            hits += [r for r in got["results"]
                     if (r.get("Award ID") or "").replace("-", "").upper() == plain]
        if len(hits) != 1 or more:
            notes = ["More than one award has this number. Pick one and use its generated_internal_id."
                     if len(hits) > 1 else "One match so far. Check the holder before you use it." if hits else
                     "No contract, vehicle or grant with exactly this number. Loans and other payments were not "
                     "searched. If the number has hyphens on paper, type them."]
            if more:
                notes.insert(0, "INCOMPLETE: many awards share this number, and more exist than were read. "
                                "Use search with --agency or --recipient.")
            return {"award_number": aid}, {"matches": [tidy(h) for h in hits], "more_exist": more}, notes
        aid = hits[0]["generated_internal_id"]
    d = call("awards/" + quote(aid, safe="") + "/")
    t = d.get("latest_transaction_contract_data") or {}
    when, rec, parent = d.get("period_of_performance") or {}, d.get("recipient") or {}, d.get("parent_award") or {}
    agency = d.get("awarding_agency") or {}
    place = d.get("place_of_performance") or {}
    out = {
        "number": d.get("piid") or d.get("fain"), "type": d.get("type_description"),
        "description": d.get("description"),
        "recipient": rec.get("recipient_name"), "recipient_uei": rec.get("recipient_uei"),
        "agency": (agency.get("toptier_agency") or {}).get("name"),
        "subagency": (agency.get("subtier_agency") or {}).get("name"),
        "office": agency.get("office_agency_name"),
        "obligated": d.get("total_obligation"),
        "current_value": d.get("base_exercised_options"),
        "ceiling": d.get("base_and_all_options"),
        "signed": d.get("date_signed"), "start": when.get("start_date"), "end": when.get("end_date"),
        "potential_end": (when.get("potential_end_date") or "")[:10] or None, "last_modified": when.get("last_modified_date"),
        "set_aside": t.get("type_set_aside_description"), "set_aside_code": t.get("type_set_aside"),
        "competition": t.get("extent_competed_description"), "competition_code": t.get("extent_competed"),
        "offers_received": t.get("number_of_offers_received"),
        "pricing": t.get("type_of_contract_pricing_description"),
        "pricing_code": t.get("type_of_contract_pricing"),
        "solicitation": t.get("solicitation_identifier"),
        "naics": " ".join(x for x in (t.get("naics"), t.get("naics_description")) if x) or None,
        "psc": t.get("product_or_service_code"),
        "parent": parent.get("piid"), "parent_id": parent.get("generated_unique_award_id"),
        "place": ", ".join(x for x in (place.get("city_name"), place.get("state_code")) if x) or None,
        "subawards": d.get("subaward_count"), "id": aid,
        "link": "https://www.usaspending.gov/award/" + quote(aid, safe=""),
    }
    return {"award": a.id}, {"award": out}, ["obligated is money committed so far. ceiling is the most it "
                                             "can reach with all options. Do not mix them."]


def history(a):
    if not AWARD_ID.fullmatch(a.id):
        raise ValueError("use the long id from 'award' or 'search' (generated_internal_id)")
    got = call("transactions/", {"award_id": a.id, "page": 1, "limit": min(a.limit, 5000),
                                 "sort": "action_date", "order": "desc" if a.newest_first else "asc"})
    keep = ("action_date", "modification_number", "action_type_description", "federal_action_obligation", "description")
    return {"award": a.id}, {"shown": len(got["results"]), "more_exist": got["page_metadata"]["hasNext"],
                             "rows": [{k: r.get(k) for k in keep} for r in got["results"]]}, []


def orders(a):
    if not a.id.startswith("CONT_IDV_"):
        raise ValueError("orders needs the long id of a vehicle. It starts with CONT_IDV_")
    got = call("idvs/awards/", {"award_id": a.id, "type": "child_awards", "page": 1,
                                "limit": min(a.limit, 100), "sort": "obligated_amount", "order": "desc"})
    return {"vehicle": a.id}, {"shown": len(got["results"]), "more_exist": got["page_metadata"]["hasNext"],
                               "rows": got["results"]}, ["Sorted by money obligated, largest first."]


def top(a):
    f = build_filters(a, a.type)
    got = call(f"search/spending_by_category/{a.by}/", {"filters": f, "limit": min(a.limit, 100), "page": 1})
    rows = [{k: r.get(k) for k in ("name", "code", "uei", "amount") if r.get(k) is not None}
            for r in got["results"]]
    when = "inside the dates you asked for" if a.since or a.until else "in all years since 2007-10-01"
    notes = [f"amount is the money obligated {when}. It can be negative."]
    if a.by == "recipient":
        notes.append("One company can appear under several names and UEIs. Check before you rank.")
    return f, {"by": a.by, "shown": len(rows), "more_exist": got["page_metadata"]["hasNext"], "rows": rows}, notes


def fiscal_year(day):
    return int(day[:4]) + (day[5:7] >= "10")


def trend(a):
    f = build_filters(a, a.type)
    got = call("search/spending_over_time/", {"group": "fiscal_year", "filters": f})
    rows = [{"fiscal_year": int(r["time_period"]["fiscal_year"]), "obligated": r["aggregated_amount"]}
            for r in got["results"]]
    now = fiscal_year(date.today().isoformat())
    if not any(r["obligated"] for r in rows):
        rows = []  # the service answers 0 for every year when a name matches nothing
    notes = [f"Fiscal year {now} is still open. Do not compare it with a full year."]
    cut = set()
    if a.since and a.since[5:] != "10-01":
        cut.add(fiscal_year(a.since))
    if a.until and a.until[5:] != "09-30":
        cut.add(fiscal_year(a.until))
    for r in rows:
        if r["fiscal_year"] in cut:
            r["part_of_year"] = True
    if cut:
        notes.insert(0, f"Your dates cover only part of fiscal year {', '.join(map(str, sorted(cut)))}. "
                        "Do not compare those with full years. A full year runs Oct 1 to Sep 30.")
    return f, {"rows": rows}, notes


def codes(a):
    got = call(f"autocomplete/{a.kind}/", {"search_text": a.text, "limit": 20})
    return {a.kind: a.text}, {"rows": got["results"]}, []


def add_filters(p):
    g = p.add_argument_group("filters")
    g.add_argument("--keyword", action="append", help="repeat for more; any of them matches")
    g.add_argument("--naics", action="append")
    g.add_argument("--psc", action="append")
    g.add_argument("--agency", help="full department name, such as 'Department of Veterans Affairs'")
    g.add_argument("--subagency", help="full name, such as 'Defense Health Agency'")
    g.add_argument("--recipient", help="company name or UEI")
    g.add_argument("--state", help="place of work, two letters")
    g.add_argument("--set-aside", action="append", help="a code, or any-small")
    g.add_argument("--min", type=float)
    g.add_argument("--max", type=float)
    g.add_argument("--since", type=a_date, help="awards with activity from this date")
    g.add_argument("--until", type=a_date)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="list awards")
    add_filters(s)
    s.add_argument("--type", choices=TYPES, default="contracts")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--sort", default="Award Amount", choices=["Award Amount", "Start Date", "End Date"])
    s.add_argument("--ascending", action="store_true")
    s.add_argument("--no-count", action="store_true", help="skip the slow total count")
    s.set_defaults(run=search)
    s = sub.add_parser("expiring", help="contracts that end in a window")
    add_filters(s)
    s.add_argument("--ends-from", type=a_date, required=True)
    s.add_argument("--ends-to", type=a_date, required=True)
    s.add_argument("--max-pages", type=int, default=20)
    s.set_defaults(run=expiring)
    s = sub.add_parser("award", help="one award in detail, by number or long id")
    s.add_argument("id")
    s.set_defaults(run=award)
    for name, fn, text in (("history", history, "every change to one award"),
                           ("orders", orders, "orders under one vehicle (IDV)")):
        s = sub.add_parser(name, help=text)
        s.add_argument("id")
        s.add_argument("--limit", type=int, default=50)
        if name == "history":
            s.add_argument("--newest-first", action="store_true")
        s.set_defaults(run=fn)
    for name, fn, text in (("top", top, "who gets or spends the most"), ("trend", trend, "totals per fiscal year")):
        s = sub.add_parser(name, help=text)
        add_filters(s)
        s.add_argument("--type", choices=TYPES, default="contracts")
        if name == "top":
            s.add_argument("--by", choices=GROUPS, default="recipient")
            s.add_argument("--limit", type=int, default=10)
        s.set_defaults(run=fn)
    s = sub.add_parser("codes", help="find a NAICS or PSC code by word")
    s.add_argument("kind", choices=["naics", "psc"])
    s.add_argument("text")
    s.set_defaults(run=codes)
    a = p.parse_args()
    if getattr(a, "limit", 1) < 1:
        p.error("--limit must be 1 or more")
    try:
        asked, out, notes = a.run(a)
        try:
            fresh = call("awards/last_updated/", tries=1, timeout=20).get("last_updated")
        except ServiceError:
            fresh = None
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except ServiceError as e:
        print(f"Error: {e}", file=sys.stderr)
        return e.code
    if "rows" in out and not out["rows"]:
        notes.insert(0, "No rows. The service does not warn about a misspelled agency, company or code. "
                        "Check the spelling with a wider question before you say there is nothing.")
    print(json.dumps({"source": "USAspending.gov", "command": a.cmd, "asked": asked,
                      "data_updated": fresh, "read_on": date.today().isoformat(), **out, "notes": notes},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
