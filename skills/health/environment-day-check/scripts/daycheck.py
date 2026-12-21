#!/usr/bin/env python3
"""Air, heat and travel notices for a health answer. No key, no login, read only.

Sends a town name, or a rounded map point, and nothing about the person.
Usage: python3 -I daycheck.py outside --place "Denver, CO" | travel --country "Kenya"
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HOSTS = {"geocoding-api.open-meteo.com", "air-quality-api.open-meteo.com", "api.weather.gov", "wwwnc.cdc.gov"}
STATES = dict(zip("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split(),
                  "Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,Florida,Georgia,Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming,District of Columbia".split(",")))
BANDS = [(50, "Good (green)"), (100, "Moderate (yellow)"), (150, "Unhealthy for Sensitive Groups (orange)"), (200, "Unhealthy (red)"), (300, "Very Unhealthy (purple)"), (10**6, "Hazardous (maroon)")]


class LookupFailed(Exception):
    pass


class Refused(Exception):
    pass


def get(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname not in HOSTS:
        raise LookupFailed("address not on the allowed list")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "health-lookup/1.0"}), timeout=25) as r:
            return r.read(8_000_000)
    except urllib.error.HTTPError as e:
        raise LookupFailed("%s answered %d" % (u.hostname, e.code))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise LookupFailed("no connection to %s (%s)" % (u.hostname, type(e).__name__))


def data(url):
    try:
        return json.loads(get(url))
    except ValueError:
        raise LookupFailed("the service sent something that is not data")


def band(aqi):
    return next(name for top, name in BANDS if aqi <= top)


def find(place):
    m = re.fullmatch(r"\s*([A-Za-z .'-]{2,40}),\s*([A-Za-z ]{2,20})\s*", place)
    if not m:
        raise Refused('give a town and state only, like "Denver, CO": no street, no number')
    town, state = m[1].strip(), STATES.get(m[2].strip().upper(), m[2].strip().title())
    if state not in STATES.values():
        raise Refused("US state not recognised (this check covers the United States)")
    q = urllib.parse.urlencode({"name": town, "count": 50, "countryCode": "US"})
    hits = [h for h in data("https://geocoding-api.open-meteo.com/v1/search?" + q).get("results") or [] if h.get("admin1") == state]
    if not hits:
        raise LookupFailed("town not found in %s: try a bigger town nearby" % state)
    return hits[0]["name"], state, round(hits[0]["latitude"], 1), round(hits[0]["longitude"], 1), hits[0].get("timezone", "America/Chicago")


def outside(place):
    town, state, la, lo, tz = find(place)
    out, bad = ["Outside in %s, %s, read %s UTC" % (town, state, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"))], False
    try:
        d = data("https://air-quality-api.open-meteo.com/v1/air-quality?" + urllib.parse.urlencode(
            {"latitude": la, "longitude": lo, "current": "us_aqi,us_aqi_pm2_5,us_aqi_ozone", "hourly": "us_aqi,uv_index", "forecast_days": 1, "timezone": tz}))
        c, h = d["current"], d["hourly"]
        if c.get("us_aqi") is None:
            raise LookupFailed("no air number for this place")
        out.append("Air now (model estimate): AQI %d, %s; fine particles %s, ozone %s" % (c["us_aqi"], band(c["us_aqi"]), c.get("us_aqi_pm2_5"), c.get("us_aqi_ozone")))
        rows = [(t[11:16], a, u) for t, a, u in zip(h["time"], h["us_aqi"], h["uv_index"]) if a is not None and u is not None and 5 <= int(t[11:13]) <= 21]
        if rows:
            lo_, hi = min(rows, key=lambda r: r[1]), max(rows, key=lambda r: r[1])
            uv = max(rows, key=lambda r: r[2])
            out.append("Today 5 AM to 9 PM: lowest AQI %d at %s, highest %d at %s; highest UV index %.0f at %s" % (lo_[1], lo_[0], hi[1], hi[0], uv[2], uv[0]))
        out.append("This is a computer model, not a monitor. When it matters, confirm at https://www.airnow.gov")
    except (LookupFailed, KeyError, TypeError) as e:
        bad = True
        out.append("Air: NOT CHECKED, %s. Look at https://www.airnow.gov" % (e if isinstance(e, LookupFailed) else "unexpected answer"))
    try:
        p = data("https://api.weather.gov/points/%s,%s" % (la, lo))["properties"]
        for q in data(p["forecast"])["properties"]["periods"][:3]:
            out.append("%s: %s F, wind %s, %s" % (q["name"], q["temperature"], q["windSpeed"], q["shortForecast"]))
        al = data("https://api.weather.gov/alerts/active?point=%s,%s" % (la, lo)).get("features", [])
        out.append("Official alerts: " + ("; ".join(a["properties"]["event"] for a in al) or "none active") + ". Source: https://www.weather.gov")
    except (LookupFailed, KeyError, TypeError) as e:
        bad = True
        out.append("Weather: NOT CHECKED, %s. Look at https://www.weather.gov" % (e if isinstance(e, LookupFailed) else "unexpected answer"))
    return out, bad


def travel(country):
    if not re.fullmatch(r"[A-Za-z .'()-]{3,40}", country.strip()):
        raise Refused("give a country name only")
    raw = get("https://wwwnc.cdc.gov/travel/rss/notices.xml")
    if b"<!ENTITY" in raw:
        raise LookupFailed("the feed has an unexpected form")
    try:
        items = ET.fromstring(raw).findall(".//item")
    except ET.ParseError:
        raise LookupFailed("the feed could not be read")
    if not items:
        raise LookupFailed("the feed is empty")
    t = lambda i, k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", i.findtext(k) or "")).strip()
    rx = re.compile(r"\b%s\b" % re.escape(country.strip()), re.I)
    named = [i for i in items if rx.search(t(i, "title") + " " + t(i, "description"))]
    world = [i for i in items if re.search(r"\b(global|worldwide|multiple countries)\b", t(i, "title"), re.I) and i not in named]
    out = ["CDC travel notices naming %s: %d of %d, checked %s" % (country.strip(), len(named), len(items), dt.date.today().isoformat())]
    for i in named + world:
        out += ["- %s (%s)" % (t(i, "title")[:200], t(i, "pubDate")[5:16]), "  " + t(i, "description")[:300], "  " + t(i, "link")]
    out.append("A regional notice may list countries only on its own page. Vaccines and medicines for a trip come from the CDC destination page (https://wwwnc.cdc.gov/travel/destinations/list) and a clinician, 4 to 6 weeks ahead.")
    return out, False


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="what", required=True)
    s.add_parser("outside").add_argument("--place", required=True)
    s.add_parser("travel").add_argument("--country", required=True)
    a = p.parse_args(argv)
    try:
        out, bad = outside(a.place) if a.what == "outside" else travel(a.country)
    except Refused as e:
        print("REFUSED: %s. Nothing was sent." % e)
        return 2
    except LookupFailed as e:
        print("LOOKUP FAILED: %s. Say it could not be checked today." % e)
        return 1
    print("\n".join(out))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
