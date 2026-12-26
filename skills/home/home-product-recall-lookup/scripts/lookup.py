#!/usr/bin/env python3
"""Free official lookups for the Home Projects bot. No key, no login, read only.

Sends only what you type. Never pass a name, street address, phone number or a
full VIN. Prints short records, each with its source link and the check date.
"No match" is not proof of safety: the tool says so.

Usage: python3 -I lookup.py <recall|vehicle|weather|energystar> [options]
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

AGENT = "home-lookup/1.0"
TODAY = dt.date.today().isoformat()
HOSTS = {"www.saferproducts.gov", "api.nhtsa.gov", "api.weather.gov", "data.energystar.gov", "geocoding-api.open-meteo.com"}
ES = {  # dataset id on data.energystar.gov, fields to show
    "heat-pump": ("w7cv-9xjt", ["seer2_btu_wh", "eer2_btu_wh", "hspf2_btu_wh", "cooling_capacity_btu_h", "cold_climate"]),
    "furnace": ("i97v-e8au", ["efficiency_afue", "fuel_type"]),
    "water-heater": ("pbpq-swnu", ["type", "storage_volume_gallons", "first_hour_rating_gallons", "uniform_energy_factor_uef", "input_volts_for_hpwh"]),
    "dehumidifier": ("mgiu-hu4z", ["dehumidifier_water_removal_capacity_per_appendix_x1_pints_day", "dehumidifier_efficiency_integrated_energy_factor_l_kwh_"]),
    "bath-fan": ("8dv7-nngq", ["airflow_1_cfm", "bathroom_and_utility_room_airflow_at_0_25_in_w_g", "sound_level_sones", "efficacy_1_cfm_w"]),
    "thermostat": ("7p2p-wkbf", ["ct_device_communication_method"]),
}


class LookupFailed(Exception):
    pass


def get(url):
    if urllib.parse.urlsplit(url).scheme != "https" or urllib.parse.urlsplit(url).hostname not in HOSTS:
        raise LookupFailed("address not on the allowed list")
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read(20_000_000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise LookupFailed("the service answered %d" % e.code)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise LookupFailed("no connection to the service (%s)" % type(e).__name__)
    except ValueError:
        raise LookupFailed("the service sent something that is not data")


def clean(text, limit=400):
    t = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", str(text or ""))).strip()
    return t if len(t) <= limit else t[:limit].rstrip() + " [cut]"


def private(text):
    """Refuse things that must not leave this machine."""
    if re.search(r"\b[A-HJ-NPR-Z0-9]{17}\b", text.upper()) or "@" in text or re.search(r"\d{3}[-. ]\d{3}[-. ]\d{4}", text) \
            or re.search(r"\b\d+\s+\w+(\s\w+)?\s+(st|street|rd|road|ave|avenue|dr|drive|ln|lane|ct|court|blvd|way|pike)\b", text, re.I):
        raise LookupFailed("this looks like a VIN, an address, an email or a phone number: leave it out")


def has_all(record, words):
    """True when every word (plural or not) stands in the recall's title, text or product names."""
    text = " ".join([str(record.get("Title") or ""), str(record.get("Description") or "")]
                    + [str(p.get("Name") or "") for p in record.get("Products") or []]).lower()
    return all((w[:-1] if len(w) > 3 and w.endswith("s") else w) in text for w in words.lower().split())


def recall(a):
    private(a.words)
    base = "https://www.saferproducts.gov/RestWebServices/Recall?"
    seen = {}
    for field in ("RecallTitle", "ProductName"):
        q = {"format": "json", field: a.words}
        if a.since:
            q["RecallDateStart"] = a.since
        for r in get(base + urllib.parse.urlencode(q)):
            seen[r.get("RecallID") or r.get("URL")] = r
    if not seen and len(a.words.split()) > 1:  # the service matches an exact phrase only: search the first word, keep what holds them all
        q = {"format": "json", "RecallTitle": a.words.split()[0]}
        if a.since:
            q["RecallDateStart"] = a.since
        seen = {r.get("RecallID") or r.get("URL"): r for r in get(base + urllib.parse.urlencode(q)) if has_all(r, a.words)}
    rows = sorted(seen.values(), key=lambda r: r.get("RecallDate") or "", reverse=True)
    out = ["CPSC recalls for '%s': %d found, checked %s" % (a.words, len(rows), TODAY)]
    for r in rows[:a.limit]:
        out += ["- %s | %s" % ((r.get("RecallDate") or "")[:10], clean(r.get("Title"), 200)),
                "  covers: " + clean(r.get("Description"), a.chars),
                "  do: " + clean("; ".join(x.get("Name", "") for x in r.get("Remedies") or []), 250),
                "  " + clean(r.get("URL"), 300)]
    if len(rows) > a.limit:
        out.append("(%d more: use narrower words or --limit)" % (len(rows) - a.limit))
    out.append("Compare the exact model, date code and marks on the unit with the notice. "
               + ("No match is not proof: try the brand alone and the product type alone, then cpsc.gov/Recalls." if not rows else "A title match alone does not mean this unit is recalled."))
    return out


def vehicle(a):
    q = urllib.parse.urlencode({"make": a.make, "model": a.model, "modelYear": a.year})
    private(a.make + " " + a.model)
    rec = get("https://api.nhtsa.gov/recalls/recallsByVehicle?" + q).get("results") or []
    out = ["NHTSA recalls for %d %s %s: %d campaigns, checked %s" % (a.year, a.make, a.model, len(rec), TODAY)]
    for r in rec[:a.limit]:
        out += ["- %s | %s" % (clean(r.get("NHTSACampaignNumber")), clean(r.get("Component"), 120)),
                "  " + clean(r.get("Summary"), a.chars), "  fix: " + clean(r.get("Remedy"), 250)]
    if len(rec) > a.limit:
        out.append("(%d more: use --limit)" % (len(rec) - a.limit))
    if a.complaints:
        c = get("https://api.nhtsa.gov/complaints/complaintsByVehicle?" + q).get("results") or []
        by = {}
        for x in c:
            for part in str(x.get("components") or "unknown").split(","):
                by[part.strip()] = by.get(part.strip(), 0) + 1
        out.append("Owner complaints: %d. Most named parts: %s. These are unproven reports, not a failure rate." % (
            len(c), ", ".join("%s %d" % kv for kv in sorted(by.items(), key=lambda kv: -kv[1])[:6]) or "none"))
    out.append("Whether THIS vehicle is open needs its own VIN: the owner types it at https://www.nhtsa.gov/recalls")
    return out


def c2f(c):
    return c * 9 / 5 + 32


def spans(values):
    """NWS grid values -> list of (start, end, value)."""
    rows = []
    for v in values:
        start, dur = v["validTime"].split("/")
        m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?)?", dur)
        if not m or v["value"] is None:
            continue
        t0 = dt.datetime.fromisoformat(start)
        rows.append((t0, t0 + dt.timedelta(days=int(m.group(1) or 0), hours=int(m.group(2) or 0)), v["value"]))
    return rows


def at(rows, t):
    for s, e, v in rows:
        if s <= t < e:
            return v
    return None


def find_windows(hours, low, high, dry_pct, gap_f, wind, need):
    """hours: list of dicts t,temp,dew,pop,wind. Returns runs of good hours of at least `need`."""
    runs, cur = [], []
    for h in hours:
        good = (None not in (h["temp"], h["dew"], h["pop"]) and low <= h["temp"] <= high and h["pop"] <= dry_pct
                and h["temp"] - h["dew"] >= gap_f and (wind is None or (h["wind"] is not None and h["wind"] <= wind)))
        if good and cur and h["t"] - cur[-1]["t"] == dt.timedelta(hours=1):
            cur.append(h)
        else:
            if len(cur) >= need:
                runs.append(cur)
            cur = [h] if good else []
    if len(cur) >= need:
        runs.append(cur)
    return runs


STATES = dict(x.split(":") for x in (
    "AL:Alabama,AK:Alaska,AZ:Arizona,AR:Arkansas,CA:California,CO:Colorado,CT:Connecticut,DE:Delaware,DC:District of Columbia,FL:Florida,GA:Georgia,"
    "HI:Hawaii,ID:Idaho,IL:Illinois,IN:Indiana,IA:Iowa,KS:Kansas,KY:Kentucky,LA:Louisiana,ME:Maine,MD:Maryland,MA:Massachusetts,MI:Michigan,"
    "MN:Minnesota,MS:Mississippi,MO:Missouri,MT:Montana,NE:Nebraska,NV:Nevada,NH:New Hampshire,NJ:New Jersey,NM:New Mexico,NY:New York,"
    "NC:North Carolina,ND:North Dakota,OH:Ohio,OK:Oklahoma,OR:Oregon,PA:Pennsylvania,RI:Rhode Island,SC:South Carolina,SD:South Dakota,"
    "TN:Tennessee,TX:Texas,UT:Utah,VT:Vermont,VA:Virginia,WA:Washington,WV:West Virginia,WI:Wisconsin,WY:Wyoming").split(","))


def stays_warm(hours, after_low, after_hours):
    """Blank the temp of any hour whose next `after_hours` drop below after_low or run past the forecast."""
    out = []
    for i, h in enumerate(hours):
        ahead = [x["temp"] for x in hours[i:i + after_hours + 1]]
        ok = len(ahead) == after_hours + 1 and None not in ahead and min(ahead) >= after_low
        out.append(h if ok else dict(h, temp=None))
    return out


def weather(a):
    private(a.city)
    a.state = STATES.get(a.state.upper(), a.state)
    g = get("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": a.city, "count": 20, "country": "US"}))
    hit = [r for r in g.get("results") or [] if (r.get("admin1") or "").lower() == a.state.lower()]
    if not hit:
        raise LookupFailed("no town called %s in %s (check the spelling)" % (a.city, a.state))
    lat, lon = round(hit[0]["latitude"], 2), round(hit[0]["longitude"], 2)
    p = get("https://api.weather.gov/points/%s,%s" % (lat, lon))["properties"]
    grid = get(p["forecastGridData"])["properties"]
    s = {k: spans(grid[k]["values"]) for k in ("temperature", "dewpoint", "probabilityOfPrecipitation", "windSpeed")}
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(p["timeZone"])
    t = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    hours = []
    for _ in range(24 * 7):
        v = {k: at(r, t) for k, r in s.items()}
        hours.append({"t": t.astimezone(tz), "temp": None if v["temperature"] is None else c2f(v["temperature"]),
                      "dew": None if v["dewpoint"] is None else c2f(v["dewpoint"]), "pop": v["probabilityOfPrecipitation"],
                      "wind": None if v["windSpeed"] is None else v["windSpeed"] / 1.609344})
        t += dt.timedelta(hours=1)
    out = ["National Weather Service forecast, %s, %s, checked %s" % (a.city, a.state, TODAY)]
    for day in sorted({h["t"].date() for h in hours}):
        d = [h for h in hours if h["t"].date() == day and h["temp"] is not None]
        if d:
            out.append("- %s: %.0f to %.0f F, rain chance up to %s%%, wind up to %.0f mph" % (
                day.strftime("%a %b %d"), min(h["temp"] for h in d), max(h["temp"] for h in d),
                max((h["pop"] for h in d if h["pop"] is not None), default="?"), max((h["wind"] or 0) for h in d)))
    if a.low_f is not None and a.high_f is not None:
        usable = hours if a.after_low_f is None else stays_warm(hours, a.after_low_f, a.after_hours)
        runs = find_windows(usable, a.low_f, a.high_f, a.max_rain_pct, a.dew_gap_f, a.max_wind_mph, a.hours)
        out.append("Windows of %d h or more at %g to %g F, rain chance %g%% or less, %g F above the dew point (limits you passed: name the label they came from):" % (
            a.hours, a.low_f, a.high_f, a.max_rain_pct, a.dew_gap_f))
        out += ["  %s to %s (%d h)" % (r[0]["t"].strftime("%a %b %d %-I %p"), (r[-1]["t"] + dt.timedelta(hours=1)).strftime("%a %b %d %-I %p"), len(r)) for r in runs[:8]] or ["  none in the next 7 days"]
        out.append("Lows after the work were NOT checked: many labels set one, add --after-low-f." if a.after_low_f is None else
                   "Every hour above also stays at %g F or warmer for the next %d h. Days too close to the end of the forecast are left out." % (a.after_low_f, a.after_hours))
        out.append("Air temperature only: surface temperature can differ. Forecasts past 3 days shift; check again the day before.")
    out.append("https://forecast.weather.gov/MapClick.php?lat=%s&lon=%s" % (lat, lon))
    return out


def energystar(a):
    private(a.words)
    ident, fields = ES[a.kind]
    rows = get("https://data.energystar.gov/resource/%s.json?%s" % (ident, urllib.parse.urlencode({"$q": a.words, "$limit": a.limit})))
    out = ["ENERGY STAR certified %s list, '%s': %d shown, checked %s" % (a.kind, a.words, len(rows), TODAY)]
    for r in rows:
        brand = r.get("brand_name") or r.get("outdoor_unit_brand_name") or r.get("energy_star_partner")
        out.append("- %s %s | %s" % (clean(brand, 60), clean(r.get("model_number"), 60),
                                     "; ".join("%s: %s" % (f.replace("_", " "), clean(r[f], 60)) for f in fields if r.get(f))))
    out.append("Not listed means not currently certified under those words, not that the product is bad. A star (*) in a model number stands for any character.")
    out.append("https://data.energystar.gov/d/" + ident)
    return out


def build():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("recall", help="consumer product recalls (CPSC)")
    s.add_argument("words"); s.add_argument("--since", type=lambda x: dt.date.fromisoformat(x).isoformat()); s.set_defaults(f=recall)
    v = sub.add_parser("vehicle", help="vehicle recalls and complaints (NHTSA)")
    v.add_argument("year", type=int); v.add_argument("make"); v.add_argument("model"); v.add_argument("--complaints", action="store_true"); v.set_defaults(f=vehicle)
    for q in (s, v):
        q.add_argument("--limit", type=int, default=5); q.add_argument("--chars", type=int, default=500)
    w = sub.add_parser("weather", help="7 days, and dry windows for paint, stain or concrete (NWS)")
    w.add_argument("city"); w.add_argument("state", help="Tennessee or TN")
    w.add_argument("--low-f", type=float); w.add_argument("--high-f", type=float); w.add_argument("--hours", type=int, default=6)
    w.add_argument("--max-rain-pct", type=float, default=20); w.add_argument("--dew-gap-f", type=float, default=5); w.add_argument("--max-wind-mph", type=float)
    w.add_argument("--after-low-f", type=float, help="lowest temperature the label allows after the work"); w.add_argument("--after-hours", type=int, default=48)
    w.set_defaults(f=weather)
    e = sub.add_parser("energystar", help="certified products and ratings")
    e.add_argument("kind", choices=sorted(ES)); e.add_argument("words"); e.add_argument("--limit", type=int, default=8); e.set_defaults(f=energystar)
    return p


def main(argv=None):
    a = build().parse_args(argv)
    try:
        print("\n".join(a.f(a)))
        return 0
    except LookupFailed as e:
        print("LOOKUP FAILED: %s. Say it was not checked; do not fill it in from memory." % e, file=sys.stderr)
        return 3
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        print("LOOKUP FAILED: the service changed its format (%s). Say it was not checked." % type(e).__name__, file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
