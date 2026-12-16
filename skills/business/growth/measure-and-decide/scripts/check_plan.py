#!/usr/bin/env python3
"""Check a tracking plan before anyone builds it. Plain Python 3, no network.

  python3 scripts/check_plan.py plan.csv
  python3 scripts/check_plan.py plan.json --ga4 --json

One row per event. Columns: event, kind, fires_on, parameters, owner, decision.
`check` (how the count is compared with a second source) is optional but wanted.
The layout is explained in references/tracking-plan.md.

Exit codes: 0 no problems (warnings may remain), 1 problems found, 2 cannot read the plan.
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

NEEDED = ("event", "kind", "fires_on", "parameters", "owner", "decision")
OPTIONAL = ("check",)
KINDS = ("lead", "sale", "step", "guardrail")
CONFIRMED = "server_success"
FIRES_ON = (CONFIRMED, "page_view", "view", "click", "form_start", "form_submit", "error", "other")
MAX_BYTES = 2_000_000

EMPTY_WORDS = {"", "-", "--", "?", "??", "tbd", "tba", "todo", "n/a", "na", "none", "null",
               "unknown", "nobody", "no one", "someone", "xxx"}
# A name that claims a finished lead or sale.
OUTCOME = re.compile(r"(^|_)(lead|leads|purchase|order|sale|sign_?up|booking|quote_request|"
                     r"request_quote|enquiry|inquiry)(_(sent|submit|submitted|complete|completed|"
                     r"success|received|confirmed|created|placed|booked|done))?$")

# Parameter names that point at a person.
PERSON_WORDS = {"phone", "telephone", "telefon", "ssn", "dob", "birthday", "birthdate", "birth",
                "passport", "password", "passwd", "iban", "cvv", "surname", "firstname", "lastname",
                "fullname", "username", "street", "address", "postcode", "zip", "zipcode", "postal",
                "latitude", "longitude", "gps"}
PERSON_WHOLE = {"name", "tel", "mail", "mobile", "cell", "ip", "lat", "lng", "lon", "contact",
                "card", "message", "comment", "comments", "note", "notes", "enquiry", "inquiry"}
PERSON_OWNERS = {"first", "last", "middle", "full", "given", "family", "maiden", "user", "customer",
                 "client", "contact", "person", "lead", "patient", "visitor", "buyer", "member",
                 "your", "my"}
NUMBER_OWNERS = {"card", "mobile", "cell", "contact", "account", "licence", "license", "social"}
TEXT_OWNERS = {"message", "comment", "comments", "enquiry", "inquiry", "note", "notes"}
PERSON_VALUES = (
    ("an email address", re.compile(r"[^\s@=&?/]+(@|%40)[^\s@=&?/]+\.[a-z]{2,}", re.I)),
    ("a phone number", re.compile(r"\+\d[\d\s().-]{7,}\d|(?<!\d)\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")),
    ("a social security number", re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")),
    ("an IP address", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}"
                                 r"(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")),
)

# Google Analytics 4 only. Pages and dates are in references/tracking-plan.md.
GA4_NAME_MAX, GA4_PARAM_MAX, GA4_VALUE_MAX = 40, 25, 100
GA4_LONG_VALUES = {"page_title": 300, "page_referrer": 420, "page_location": 1000}
GA4_EVENTS = set("""ad_impression app_remove app_store_refund app_store_subscription_cancel
app_store_subscription_renew click error file_download first_open first_visit form_start
form_submit in_app_purchase page_view scroll session_start user_engagement view_complete
video_progress video_start view_search_results""".split())
GA4_EVENT_PREFIX = ("query_id",)
GA4_PARAM_PREFIX = ("_", "firebase_", "ga_", "google_", "gtag.")
GA4_PARAMS = set("""cid customer_id customerid dclid gclid session_id sessionid sfmc_id sid
srsltid uid user_id userid""".split())


class Unreadable(ValueError):
    """The file is not a tracking plan this script can read."""


# ---------- reading ----------

def clean(value):
    return " ".join(str(value).split()) if value is not None else ""


def show(text):
    """Plan text is outside text: print it short and on one line."""
    return "".join(c if c.isprintable() else "?" for c in str(text))[:60]


def header_name(text):
    return re.sub(r"[\s-]+", "_", clean(text).lower())


def check_header(names):
    if len(set(names)) != len(names):
        raise Unreadable("a column name appears twice.")
    missing = [n for n in NEEDED if n not in names]
    if missing:
        raise Unreadable(f"missing column: {', '.join(missing)}. Needed: {', '.join(NEEDED)}.")


def read_csv(text):
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        rows = [(reader.line_num, row) for row in reader]
    except csv.Error as problem:
        raise Unreadable(f"broken CSV: {problem}. Check the quotes.") from None
    rows = [(line, row) for line, row in rows if any(clean(cell) for cell in row)]
    if not rows:
        raise Unreadable("the file is empty.")
    names = [header_name(cell) for cell in rows[0][1]]
    check_header(names)
    out = []
    for line, row in rows[1:]:
        if len(row) != len(names):
            raise Unreadable(f"line {line} has {len(row)} cells, the header has {len(names)}. "
                             "Put quotes around a cell that contains a comma.")
        out.append((f"line {line}", dict(zip(names, row))))
    return out


def read_json(text):
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as problem:
        raise Unreadable(f"broken JSON: {show(problem)}.") from None
    if isinstance(data, dict):
        data = data.get("events")
    if not isinstance(data, list):
        raise Unreadable('expected a list of events, or {"events": [...]}.')
    out = []
    for number, row in enumerate(data, 1):
        if not isinstance(row, dict):
            raise Unreadable(f"event {number} is not an object.")
        row = {header_name(key): value for key, value in row.items()}
        for key in NEEDED + OPTIONAL:
            value = row.get(key)
            if key != "parameters" and value is not None and not isinstance(value, str):
                raise Unreadable(f"event {number}: `{key}` must be text.")
        out.append((f"event {number}", row))
    return out


def read_plan(path):
    path = Path(path)
    kind = path.suffix.lower()
    if kind not in (".csv", ".json"):
        raise Unreadable("the plan must be a .csv or .json file.")
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    except OSError as problem:
        raise Unreadable(f"cannot open the file: {problem.strerror}.") from None
    if len(raw) > MAX_BYTES:
        raise Unreadable("the file is over 2 MB. That is not a tracking plan.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Unreadable("the file is not UTF-8 text. Save it as CSV UTF-8.") from None
    rows = read_csv(text) if kind == ".csv" else read_json(text)
    if not rows:
        raise Unreadable("the plan has no events.")
    return rows


def split_parameters(value):
    """'a; b=example' or ['a'] or {'a': 'example'} gives [(name, example or None)]."""
    if value is None:
        return []
    if isinstance(value, dict):
        return [(clean(k), None if v is None else clean(v)) for k, v in value.items()]
    if isinstance(value, str):
        value = value.split(";")
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        return None
    out = []
    for item in value:
        if clean(item) and clean(item).lower() not in EMPTY_WORDS:
            name, sign, example = item.partition("=")
            out.append((clean(name), clean(example) if sign else None))
    return out


# ---------- checks ----------

def points_at_person(name):
    """Does this parameter name suggest personal data?"""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    words = [w for w in re.split(r"[^a-z0-9]+", spaced) if w]
    joined = "".join(words)
    if "email" in joined or re.search(r"(?<!smart)(?<!head)(?<!micro)phone", joined):
        return True
    if PERSON_WORDS & set(words) or joined in PERSON_WHOLE:
        return True
    if len(words) < 2:
        return False
    before = words[-2]
    return ((words[-1] == "name" and before in PERSON_OWNERS)
            or (words[-1] in ("number", "no") and before in NUMBER_OWNERS)
            or (words[-1] in ("text", "body") and before in TEXT_OWNERS)
            or (before == "ip"))


def check_rows(rows, ga4=False):
    found = []

    def add(level, where, event, text):
        found.append({"level": level, "where": where, "event": show(event), "text": text})

    seen, shapes, outcomes = {}, {}, 0
    for where, row in rows:
        event = clean(row.get("event"))
        kind = header_name(row.get("kind"))
        fires = header_name(row.get("fires_on"))

        def problem(text, where=where, event=event):
            add("problem", where, event, text)

        def warn(text, where=where, event=event):
            add("warning", where, event, text)

        # Name
        if not event:
            problem("No event name.")
        elif not re.fullmatch(r"[a-z][a-z0-9_]*", event):
            problem("Illegal event name. Use small letters, numbers and underscores, "
                    "and start with a letter.")
        if event:
            key = re.sub(r"[^a-z0-9]+", "", event.lower())
            shape = tuple(sorted(w for w in re.split(r"[^a-z0-9]+", event.lower()) if w))
            if key in seen:
                problem(f"Duplicate of {seen[key]}. One event, one row, one place it fires.")
            elif shape in shapes:
                warn(f"Same words as {shapes[shape]}. Are these two names for one thing?")
            seen.setdefault(key, where)
            shapes.setdefault(shape, where)

        # Kind and trigger
        if kind not in KINDS:
            problem(f"`kind` must be one of: {', '.join(KINDS)}.")
        if fires not in FIRES_ON:
            problem(f"`fires_on` must be one of: {', '.join(FIRES_ON)}.")
        elif kind in ("lead", "sale"):
            if fires != CONFIRMED:
                problem(f"A {kind} fires on `{fires}`. Count it only after the server confirms it "
                        f"(`{CONFIRMED}`). A press or a page load is not a {kind}.")
        elif kind in KINDS and fires != CONFIRMED and OUTCOME.search(event.lower()):
            problem(f"The name reads like a finished lead or sale, but it fires on `{fires}`. "
                    "Fire it on server success, or rename it to the attempt, such as lead_form_click.")
        outcomes += kind in ("lead", "sale")

        # Owner, decision, second source
        owner = clean(row.get("owner"))
        if owner.lower() in EMPTY_WORDS:
            problem("No owner. Name the role that fixes it when it breaks.")
        elif PERSON_VALUES[0][1].search(owner):
            warn("The owner is an email address. Use a role.")
        if clean(row.get("decision")).lower() in EMPTY_WORDS:
            problem("No decision. If no choice depends on this event, do not track it.")
        if clean(row.get("check")).lower() in EMPTY_WORDS:
            warn("No `check`. Say which second source the count is compared with.")

        # Parameters
        params = split_parameters(row.get("parameters"))
        if params is None:
            problem("`parameters` must be text, a list of text, or names with example values.")
            continue
        names = [name for name, _ in params]
        for name, example in params:
            label = show(name)
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
                problem(f"Illegal parameter name `{label}`. Use letters, numbers and underscores.")
            if points_at_person(name):
                problem(f"Parameter `{label}` looks like personal data. Remove it. "
                        "Hashing does not make it safe.")
            for what, pattern in PERSON_VALUES:
                if pattern.search(example or ""):
                    problem(f"The example for `{label}` looks like {what}. Remove it.")
                    break
            if ga4:
                if len(name) > GA4_NAME_MAX:
                    problem(f"GA4: parameter name `{label}` is over {GA4_NAME_MAX} characters.")
                if name.lower().startswith(GA4_PARAM_PREFIX):
                    problem(f"GA4: parameter `{label}` starts with a reserved prefix.")
                if name.lower() in GA4_PARAMS:
                    warn(f"GA4: `{label}` is reserved and cannot become a custom dimension.")
                limit = GA4_LONG_VALUES.get(name.lower(), GA4_VALUE_MAX)
                if len(example or "") > limit:
                    problem(f"GA4: the example for `{label}` is over {limit} characters.")
        low = [name.lower() for name in names]
        if len(set(low)) != len(low):
            problem("The same parameter is listed twice.")
        if kind == "sale":
            if not {"transaction_id", "order_id"} & set(low):
                warn("No transaction_id or order_id. A reloaded page could count one sale twice.")
            if "value" not in low:
                warn("No value. You will know the number of sales, not what they were worth.")
        if "value" in low and "currency" not in low:
            warn("`value` without `currency`. An amount needs both.")

        if ga4 and event:
            if len(event) > GA4_NAME_MAX:
                problem(f"GA4: the event name is over {GA4_NAME_MAX} characters.")
            if event.lower() in GA4_EVENTS or event.lower().startswith(GA4_EVENT_PREFIX):
                problem("GA4: this name is reserved. If GA4 collects it by itself, leave it out of "
                        "the plan. If it is your own event, rename it.")
            if len(params) > GA4_PARAM_MAX:
                problem(f"GA4: over {GA4_PARAM_MAX} parameters on one event.")
    if not outcomes:
        add("warning", "plan", "", "No lead or sale in the plan. Nothing here can judge a change.")
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", help="tracking plan, .csv or .json")
    parser.add_argument("--ga4", action="store_true", help="also apply Google Analytics 4 limits")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        rows = read_plan(args.plan)
    except Unreadable as problem:
        print(f"Cannot read the plan: {problem}", file=sys.stderr)
        return 2
    found = check_rows(rows, args.ga4)
    problems = sum(f["level"] == "problem" for f in found)
    warnings = len(found) - problems
    if args.json:
        print(json.dumps({"passed": not problems, "events": len(rows), "problems": problems,
                          "warnings": warnings, "findings": found}, indent=2))
    else:
        for level in ("problem", "warning"):
            for item in (f for f in found if f["level"] == level):
                name = f" {item['event']}" if item["event"] else ""
                print(f"{level.upper()} {item['where']}{name}: {item['text']}")
        print(f"{'PROBLEMS FOUND' if problems else 'PASSED'}. Events: {len(rows)}. "
              f"Problems: {problems}. Warnings: {warnings}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
