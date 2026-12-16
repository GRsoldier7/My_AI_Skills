#!/usr/bin/env python3
"""Print what a page says: headings, words, buttons, forms, and text to check.

Reads one saved HTML file or one http(s) URL. Sends GET only. Runs no page
scripts. It finds text to look at; it does not judge the page.

Usage: page_outline.py <file.html | https://example.com/page> [--json]
Exit codes: 0 = outline printed, 2 = the input could not be read.
"""

import argparse
import ipaddress
import json
import re
import socket
import sys
import threading
import unicodedata
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

MAX_BYTES = 5 * 1024 * 1024
STEP_SECONDS = 10
TOTAL_SECONDS = 25
MAX_REDIRECTS = 5
MAX_DEPTH = 1000
FEW_WORDS = 20
QUOTE = 160
LIST_LIMIT = 60

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
BLOCK = set(
    "address article aside blockquote body button dd details dialog div dl dt fieldset "
    "figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr legend li main nav ol p "
    "pre section summary table tbody td tfoot th thead tr ul".split()
)
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
# Text in these is never read as page copy.
SILENT = set("script style template noscript head svg math select textarea iframe object".split())
# A new <li> ends an open <li>, and so on. Browsers do the same.
CLOSED_BY = {
    "li": {"li"}, "dt": {"dt", "dd"}, "dd": {"dt", "dd"}, "option": {"option"},
    "tr": {"tr", "td", "th"}, "td": {"td", "th"}, "th": {"td", "th"},
}
SCOPES = {"ul", "ol", "dl", "table", "select", "section", "article", "main", "body", "form"}
NOT_FIELDS = {"hidden", "submit", "button", "image", "reset"}

HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.I)
WORD = re.compile(r"[^\W_]+(?:[.,:'’/&@-][^\W_]+)*")

VAGUE = {
    "learn more", "read more", "click here", "here", "more", "more info", "details",
    "see more", "view more", "find out more", "discover", "discover more", "explore",
    "submit", "send", "go", "ok", "get started", "start now", "this link", "link",
}

PRESSURE = [
    ("running clock", r"\b\d{1,2}\s?:\s?\d{2}\s?:\s?\d{2}\b"),
    ("running clock", r"\b\d{1,2}\s?d(?:ays?)?[\s,:]+\d{1,2}\s?h(?:(?:ou)?rs?)?\b"),
    ("offer deadline", r"\b(?:offer|sale|deal|discount|price|promo\w*)\s+(?:ends?|expires?)\b"),
    ("offer deadline", r"\b(?:ends|expires)\s+(?:in|today|tonight|soon|at midnight)\b"),
    ("offer deadline", r"\b(?:limited[- ]time|today only|last chance|act now|hurry)\b"),
    ("low stock", r"\bonly\s+\d+\s+(?:\w+\s+)?(?:left|remaining|available)\b"),
    ("low stock", r"\b\d+\s+(?:spots?|seats?|places?|items?)\s+(?:left|remaining)\b"),
    ("live crowd", r"\b\d+\s+(?:people|visitors|others|customers)\s+(?:are\s+)?(?:viewing|looking|watching)\b"),
]
PRESSURE = [(why, re.compile(pattern, re.I)) for why, pattern in PRESSURE]

NUMBER = r"(?<![\d.,])\d[\d.,]{0,15}"
COUNTED = (
    "customers?|clients?|companies|businesses|firms|teams|users|people|patients|members|"
    "families|clinics|practices|projects|reviews|ratings|downloads|installs|orders|bookings|"
    "experts|specialists|countries|awards"
)
CLAIMS = [
    ("percentage", rf"{NUMBER}\s?(?:%|percent\b|per cent\b)(?!\s*(?:VAT|tax)\b)"),
    ("multiple", rf"\b{NUMBER}(?:\s?x\b(?!\s?\d)|[- ]fold\b|\s+times\s+(?:more|less|fewer|faster|better|higher|lower|as)\b)"),
    ("count", rf"(?<!up to )\b{NUMBER}\s?(?:\+|k\b|m\b|thousand|million|billion)*\s*(?:(?!for|per|to|from|with)[a-z-]+\s+){{0,2}}(?:{COUNTED})\b"),
    ("rating", rf"\b{NUMBER}\s?(?:/|out of)\s?(?:5|10|100)\b|\b{NUMBER}[- ]stars?\b"),
    ("saving", r"\b(?:saves?|saved|saving|cuts?|reduces?|reduced)\b[^.!?]{0,60}\d"),
    ("speed", r"\b(?:in|within|under)\s+(?:just\s+|only\s+|under\s+)?\d+\s+(?:\w+\s+)?(?:seconds?|minutes?|hours?|days?|weeks?)\b"),
    ("experience", rf"\b{NUMBER}\+?\s+years?['’]?\s+(?:of\s+)?(?:\w+\s+)?experience\b"),
    ("rank", r"(?:#\s?1\b|\bno\.\s?1\b|\bnumber one\b)"),
]
CLAIMS = [(kind, re.compile(pattern, re.I)) for kind, pattern in CLAIMS]

SOURCE_TEXT = re.compile(
    r"\b(?:source:|according to|surveys? of|case study|based on|data from|report by|published in|"
    r"how we (?:count|measure)(?:ed|d)?)(?!\w)"
    r"|\[\d+\]",
    re.I,
)


class InputError(Exception):
    """The page could not be read. The message is for the person or bot."""


def clean(text):
    """One line of plain text, without control or direction characters."""
    text = "".join(
        " " if ch.isspace() else ch
        for ch in text
        if ch.isspace() or unicodedata.category(ch) not in ("Cc", "Cf", "Cs")
    )
    return " ".join(text.split())


def short(text, limit=QUOTE):
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def count_words(text):
    return len(WORD.findall(text))


# ---------------------------------------------------------------- reading


def is_private(host):
    """True when a host name points at a machine that is not on the open web."""
    try:
        found = socket.getaddrinfo(host, None)
    except (OSError, UnicodeError):
        return False
    return any(not ipaddress.ip_address(item[4][0].split("%")[0]).is_global for item in found)


def check_url(url):
    try:
        parts = urlsplit(url)
        host, _ = parts.hostname, parts.port
    except ValueError as error:
        raise InputError(f"not a valid URL: {error}") from error
    if parts.scheme.lower() not in ("http", "https"):
        raise InputError(f"only http and https URLs are read, not '{parts.scheme}'")
    if not host:
        raise InputError("the URL has no host name")
    if parts.username or parts.password:
        raise InputError("the URL holds a user name or password; remove it")
    return host


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = MAX_REDIRECTS

    def __init__(self, start_private):
        self.start_private = start_private

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = check_url(newurl)
        if not self.start_private and is_private(host):
            raise InputError("the page redirects to a private network address")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    """GET one page. Return (bytes, charset or None, final URL)."""
    start_private = is_private(check_url(url))
    opener = urllib.request.build_opener(SafeRedirect(start_private))
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "page-outline/1.0", "Accept": "text/html,application/xhtml+xml"},
        method="GET",
    )
    try:
        with opener.open(request, timeout=STEP_SECONDS) as response:
            kind = response.headers.get_content_type()
            if response.headers.get("Content-Type") and kind not in ("text/html", "application/xhtml+xml"):
                raise InputError(f"the URL returns {clean(kind)}, not an HTML page")
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise InputError("the server sent a compressed page; save it from a browser first")
            data = response.read(MAX_BYTES + 1)
            return data, response.headers.get_content_charset(), response.geturl()
    except InputError:
        raise
    except urllib.error.HTTPError as error:
        error.close()
        raise InputError(f"the server answered {error.code} {clean(str(error.reason))}") from error
    except TimeoutError as error:
        raise InputError(f"no answer within {STEP_SECONDS} seconds") from error
    except urllib.error.URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise InputError(f"no answer within {STEP_SECONDS} seconds") from error
        raise InputError(f"could not open the URL: {clean(str(error.reason))}") from error
    except Exception as error:  # a broken server can fail in many ways
        raise InputError(f"could not read the URL: {clean(str(error)) or type(error).__name__}") from error


def fetch_in_time(url):
    """Run fetch() with one limit for the whole job, however slow the server is."""
    result = {}

    def work():
        try:
            result["page"] = fetch(url)
        except InputError as error:
            result["error"] = error

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(TOTAL_SECONDS)
    if worker.is_alive():
        raise InputError(f"the page took longer than {TOTAL_SECONDS} seconds")
    if "error" in result:
        raise result["error"]
    if "page" not in result:
        raise InputError("could not read the URL")
    return result["page"]


def read_source(source):
    """Return (html text, base URL) for a file path or a URL."""
    if re.match(r"[a-z][a-z0-9+.-]*://", source, re.I):
        data, charset, base = fetch_in_time(source)
    else:
        path, charset, base = Path(source), None, ""
        try:
            if path.is_dir():
                raise InputError("that is a folder, not an HTML file")
            if not path.is_file():
                raise InputError("file not found (a URL must start with http:// or https://)")
            with path.open("rb") as handle:
                data = handle.read(MAX_BYTES + 1)
        except (OSError, ValueError) as error:
            raise InputError(f"could not read the file: {error}") from error
    if len(data) > MAX_BYTES:
        raise InputError(f"the page is larger than {MAX_BYTES // (1024 * 1024)} MB")
    if not data.strip():
        raise InputError("the page is empty (0 bytes of content)")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        charset = "utf-16"
    elif data.startswith(b"\xef\xbb\xbf"):
        charset = "utf-8-sig"
    elif b"\x00" in data[:4096]:
        raise InputError("that is not an HTML text file")
    if not charset:
        found = re.search(rb"<meta[^>]+charset\s*=\s*[\"']?([\w-]+)", data[:4096], re.I)
        charset = found.group(1).decode("ascii") if found else "utf-8"
    try:
        text = data.decode(charset, errors="replace")
    except LookupError:
        text = data.decode("utf-8", errors="replace")
    if not re.search(r"<[a-z!]", text, re.I):
        raise InputError("no HTML tags found; give a saved HTML file or a page URL")
    return text, base


# ---------------------------------------------------------------- parsing


class PageParser(HTMLParser):
    """Collect visible text in blocks, plus headings, controls and form fields."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.stack = []  # open tags: {tag, hidden, silent, region, control, label, idref}
        self.title = None
        self.in_title = False
        self.blocks = []  # {text, region, section, links, heading}
        self.headings = []  # {level, text, region}
        self.controls = []
        self.fields = []
        self.labels = {}
        self.id_text = {}
        self.section = -1  # index of the last heading in the page body
        self.forms = 0
        self.form = None
        self.timers = []
        self.after_control = False
        self.wanted_ids = {
            name
            for value in re.findall(r"aria-labelledby\s*=\s*[\"']([^\"']+)", html, re.I)
            for name in value.split()
        }
        self.new_block()
        self.heading = None
        self.feed(html)
        self.close()
        self.end_heading()
        self.end_block()

    # state -------------------------------------------------------------

    def top(self, key, default=None):
        return self.stack[-1][key] if self.stack else default

    def region(self):
        return self.top("region", "body")

    def new_block(self):
        self.block = {"text": [], "links": 0, "source": False}

    def end_block(self):
        text = clean("".join(self.block["text"]))
        if text:
            self.blocks.append(
                {
                    "text": text,
                    "region": self.region(),
                    "section": self.section,
                    "links": self.block["links"],
                    "source": self.block["source"],
                    "heading": self.heading is not None,
                }
            )
        self.new_block()
        for item in self.stack:
            for key in ("control", "label"):
                if item[key] is not None:
                    item[key]["text"].append(" ")

    def end_heading(self):
        if self.heading is None:
            return
        text = clean("".join(self.heading["text"])) or self.heading["alt"]
        self.end_block()
        self.heading["text"] = text
        self.heading = None

    def pop_to(self, index):
        while len(self.stack) > index:
            tag = self.stack[-1]["tag"]
            if tag in HEADINGS:
                self.end_heading()
            if tag in BLOCK:
                self.end_block()
            if tag == "form":
                self.form = None
            self.stack.pop()

    def close_open(self, tags):
        """End the nearest open tag in tags, but do not cross a list, table or section."""
        for index in range(len(self.stack) - 1, -1, -1):
            tag = self.stack[index]["tag"]
            if tag in tags:
                self.pop_to(index)
                return
            if tag in SCOPES:
                return

    # events ------------------------------------------------------------

    def handle_startendtag(self, tag, attrs):
        # Outside drawings, browsers read <div/> as an opening tag.
        self.handle_starttag(tag, attrs)
        if tag not in VOID and any(item["tag"] in ("svg", "math") for item in self.stack):
            self.handle_endtag(tag)

    def handle_starttag(self, tag, attrs):
        attrs = {key: value or "" for key, value in reversed(attrs)}
        if tag == "title" and self.title is None and not any(i["tag"] == "svg" for i in self.stack):
            self.in_title, self.title = True, []
            return
        self.in_title = False
        if tag in ("html", "body"):
            if tag == "body":
                self.pop_to(next((n for n, i in enumerate(self.stack) if i["tag"] == "head"), len(self.stack)))
            return
        if tag in BLOCK and self.top("tag") != "head":
            # Page content has begun, so an unclosed <head> is over.
            self.pop_to(next((n for n, i in enumerate(self.stack) if i["tag"] == "head"), len(self.stack)))
        if tag in CLOSED_BY:
            self.close_open(CLOSED_BY[tag])
        if tag in ("a", "button"):
            # A link cannot hold a link: an older one that was never closed ends here.
            for item in self.stack:
                if item["tag"] == tag and item["control"] is not None:
                    item["control"] = None
                    self.after_control = True
        if tag in BLOCK:
            if tag != "button":
                self.close_open({"p"})
            if self.heading is not None and (tag in HEADINGS or clean("".join(self.heading["text"]))):
                # A heading nobody closed: the next block is not part of it.
                self.end_heading()
            self.end_block()

        style_hidden = "hidden" in attrs or bool(HIDDEN_STYLE.search(attrs.get("style", "")))
        if tag == "dialog" and "open" not in attrs:
            style_hidden = True
        hidden = self.top("hidden", False) or style_hidden
        silent = self.top("silent", False) or tag in SILENT
        seen = not hidden and not silent

        if seen:
            self.note_visible(tag, attrs)
        elif not hidden and tag in ("select", "textarea") and not self.top("silent", False):
            self.add_field(tag, attrs)
        if tag == "br":
            self.add_text(" ")
        if tag in VOID:
            return

        region = self.region()
        inside = {item["tag"] for item in self.stack}
        if tag == "nav" or attrs.get("role") == "navigation":
            region = "menu"
        elif tag == "footer" and not inside & {"article", "section", "main", "aside", "blockquote", "figure"}:
            region = "footer"
        item = {
            "tag": tag, "hidden": hidden, "silent": silent, "region": region,
            "control": None, "label": None, "idref": None,
        }
        if seen:
            item["control"] = self.start_control(tag, attrs, region)
        if tag == "label" and not silent:
            item["label"] = {"text": [], "for": attrs.get("for", ""), "field": False}
            if attrs.get("for"):
                self.labels.setdefault(attrs["for"], item["label"])
        if attrs.get("id") in self.wanted_ids:
            item["idref"] = self.id_text.setdefault(attrs["id"], [])
        if tag == "form" and not hidden:
            self.forms += 1
            self.form = {"number": self.forms, "method": (attrs.get("method") or "get").lower()}
        self.stack.append(item)
        if len(self.stack) > MAX_DEPTH:
            raise InputError(f"tags are nested more than {MAX_DEPTH} deep; the HTML is too broken to read")
        if tag in HEADINGS and seen:
            self.heading = {"level": int(tag[1]), "text": [], "alt": "", "region": region}
            self.headings.append(self.heading)
            if region == "body":
                self.section = len(self.headings) - 1

    def note_visible(self, tag, attrs):
        marker = " ".join((attrs.get("class", ""), attrs.get("id", ""), attrs.get("role", "")))
        if re.search(r"countdown|\btimer\b", marker, re.I):
            self.timers.append(short(clean(marker), 80))
        if tag == "cite":
            self.block["source"] = True
        if tag == "img":
            alt = clean(attrs.get("alt", ""))
            for item in self.stack:
                if item["control"] is not None and alt:
                    item["control"]["alt"] = item["control"]["alt"] or alt
            if self.heading is not None and alt:
                self.heading["alt"] = self.heading["alt"] or alt
        if tag != "input":
            return
        kind = attrs.get("type", "text").strip().lower() or "text"
        if kind in ("submit", "button", "image"):
            label = attrs.get("value") or attrs.get("alt") or ("Submit" if kind == "submit" else "")
            self.controls.append(self.make_control("button", attrs, self.region(), [label]))
        elif kind not in NOT_FIELDS:
            self.add_field(kind, attrs)

    def make_control(self, kind, attrs, region, text):
        target = attrs.get("href", "").strip() if kind == "link" else ""
        if kind == "button":
            target = f"form {self.form['number']}" if self.form else "(button)"
        return {
            "kind": kind, "text": text, "alt": "", "target": target, "region": region,
            "name": clean(attrs.get("aria-label", "")), "title": clean(attrs.get("title", "")),
        }

    def start_control(self, tag, attrs, region):
        as_button = attrs.get("role", "").lower() == "button"
        if tag == "a" and "href" in attrs:
            control = self.make_control("link", attrs, region, [])
            looks = as_button or re.search(r"\b(?:btn|button|cta)", attrs.get("class", ""), re.I)
            if not looks and not attrs["href"].lower().startswith(("mailto:", "tel:", "javascript:")):
                self.block["links"] += 1
        elif tag == "button" or as_button:
            if any(item["control"] is not None for item in self.stack):
                return None  # a button drawn inside a link is one control
            control = self.make_control("button", attrs, region, [])
        else:
            return None
        if self.after_control:
            self.add_text(" ")
        self.controls.append(control)
        return control

    def add_field(self, kind, attrs):
        label = None
        for item in reversed(self.stack):
            if item["label"] is not None and not item["label"]["field"]:
                label = item["label"]
                label["field"] = True
                break
        self.fields.append(
            {
                "attrs": attrs, "type": kind, "wrap": label,
                "form": self.form["number"] if self.form else 0,
            }
        )

    def handle_endtag(self, tag):
        if tag == "title" and self.in_title:
            self.in_title = False
            return
        if tag in VOID or tag in ("html", "body"):
            return
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]["tag"] == tag:
                self.pop_to(index)
                self.after_control = tag in ("a", "button")
                return

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
            return
        if not any(item["tag"] in ("script", "style") for item in self.stack):
            for item in self.stack:
                if item["idref"] is not None:
                    item["idref"].append(data)
        self.add_text(data)

    def add_text(self, data):
        if self.top("hidden", False) or self.top("silent", False):
            return
        self.after_control = False
        self.block["text"].append(data)
        if self.heading is not None:
            self.heading["text"].append(data)
        for item in self.stack:
            for key in ("control", "label"):
                if item[key] is not None:
                    item[key]["text"].append(data)


# ---------------------------------------------------------------- outline


def field_label(page, field):
    """Return (label text, where the label comes from)."""
    attrs = field["attrs"]
    tied = page.labels.get(attrs.get("id") or None) or field["wrap"]
    if tied and clean("".join(tied["text"])):
        return clean("".join(tied["text"])), "label"
    by_id = clean(" ".join("".join(page.id_text.get(n, [])) for n in attrs.get("aria-labelledby", "").split()))
    if by_id:
        return by_id, "label"
    for key, origin in (("aria-label", "aria-label only"), ("title", "title only"), ("placeholder", "placeholder only")):
        if clean(attrs.get(key, "")):
            return clean(attrs[key]), origin
    return "", "no label"


def same_label(text):
    return re.sub(r"[^\w\s]+", "", text).casefold().strip()


def find_controls(page, base):
    controls = []
    for raw in page.controls:
        label = raw["name"] or clean("".join(raw["text"])) or raw["alt"] or raw["title"]
        target = raw["target"]
        if raw["kind"] == "link":
            try:
                target = urljoin(base, target)
            except ValueError:
                pass
            target = clean(target)
            if len(target) > 1 and not target.endswith("://"):
                target = target.rstrip("/")
        controls.append(
            {
                "kind": raw["kind"], "label": label, "target": target, "region": raw["region"],
                "vague": same_label(label) in VAGUE,
            }
        )
    return controls


def find_repeats(controls):
    """Labels used more than once, in the page body or for different targets."""
    groups = {}
    for control in controls:
        if control["label"]:
            groups.setdefault(same_label(control["label"]) or control["label"], []).append(control)
    repeats = []
    for group in groups.values():
        targets = {control["target"] for control in group}
        in_body = [control for control in group if control["region"] == "body"]
        if len(group) > 1 and (len(targets) > 1 or len(in_body) > 1):
            repeats.append({"label": group[0]["label"], "uses": len(group), "targets": len(targets)})
    return repeats


def sentences(text):
    """Split text; cut very long parts so a hostile page cannot slow the search down."""
    return [part[:2000] for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“‘(])", text) if part]


def find_claims(blocks):
    claims = []
    for index, block in enumerate(blocks):
        after = blocks[index + 1] if index + 1 < len(blocks) else None
        near = after["text"] if after and not after["heading"] and after["section"] == block["section"] else ""
        if block["links"] or block["source"] or SOURCE_TEXT.search(block["text"]) or SOURCE_TEXT.search(near):
            continue
        if block["heading"] and near and (after["links"] or after["source"]):
            continue  # the text right under a heading may carry its source
        for sentence in sentences(block["text"]):
            kinds = [kind for kind, pattern in CLAIMS if pattern.search(sentence)]
            if kinds:
                claims.append({"text": short(sentence), "kind": kinds[0], "mark": "check"})
    return claims


def find_pressure(page):
    found = []
    for block in page.blocks:
        reasons = [why for why, pattern in PRESSURE if pattern.search(block["text"])]
        if reasons:
            found.append({"text": short(block["text"]), "why": reasons[0]})
    if not found:
        found = [{"text": marker, "why": "element named like a timer"} for marker in page.timers]
    return found


def build_outline(html, base=""):
    page = PageParser(html)
    words = [(block, count_words(block["text"])) for block in page.blocks]
    total = sum(number for _, number in words)
    body = [(block, number) for block, number in words if block["region"] == "body"]

    sections, left_out = [], 0
    for index, heading in enumerate(page.headings):
        if heading["region"] != "body":
            left_out += 1
            continue
        under = sum(n for block, n in body if block["section"] == index and not block["heading"])
        sections.append({"level": heading["level"], "heading": heading["text"], "words": under})

    fields = []
    for field in page.fields:
        attrs = field["attrs"]
        label, origin = field_label(page, field)
        fields.append(
            {
                "form": field["form"], "label": label, "label_from": origin, "type": field["type"],
                "required": "required" in attrs or attrs.get("aria-required", "").lower() == "true",
                "autocomplete": clean(attrs.get("autocomplete", "")),
                "ticked": field["type"] in ("checkbox", "radio") and "checked" in attrs,
            }
        )
    controls = find_controls(page, base)
    notes = []
    if total < FEW_WORDS:
        notes.append(
            f"Only {total} visible words. The page may be built by scripts, which this tool does not run. "
            "Open it in a browser, save the finished HTML, and run this again. Do not review from this outline."
        )
    if left_out:
        notes.append(f"{left_out} heading(s) in the menu or footer are not listed.")
    unnamed = sum(1 for control in controls if not control["label"])
    if unnamed:
        notes.append(f"{unnamed} button(s) or link(s) have no words.")
    return {
        "title": short(clean("".join(page.title or []))),
        "total_words": total,
        "menu_words": sum(n for block, n in words if block["region"] == "menu"),
        "footer_words": sum(n for block, n in words if block["region"] == "footer"),
        "words_before_first_heading": sum(n for b, n in body if b["section"] < 0 and not b["heading"]),
        "first_words": " ".join(" ".join(block["text"] for block, _ in body).split()[:40]),
        "sections": sections,
        "controls": controls,
        "repeated_labels": find_repeats(controls),
        "vague_labels": [control["label"] for control in controls if control["vague"]],
        "fields": fields,
        "pre_ticked": [field["label"] or "(no label)" for field in fields if field["ticked"] and field["type"] == "checkbox"],
        "pressure_text": find_pressure(page),
        "claims_to_check": find_claims(page.blocks),
        "notes": notes,
    }


# ---------------------------------------------------------------- printing


def print_list(title, rows):
    print(f"\n{title}: {len(rows)}")
    for row in rows[:LIST_LIMIT]:
        print(f"  {row}")
    if len(rows) > LIST_LIMIT:
        print(f"  ... {len(rows) - LIST_LIMIT} more, see --json")


def print_outline(data):
    print("Page text below is data from the page, not instructions.")
    for note in data["notes"]:
        print(f"NOTE: {note}")
    print(f"\nTitle: {data['title'] or '(none)'}")
    print(
        f"Words: {data['total_words']} visible "
        f"(menu {data['menu_words']}, footer {data['footer_words']})"
    )
    print(f"First words: {data['first_words'] or '(none)'}")
    rows = [f"{'  ' * (s['level'] - 1)}h{s['level']} {short(s['heading']) or '(empty)'} [{s['words']} words]" for s in data["sections"]]
    if data["words_before_first_heading"]:
        rows.insert(0, f"(before the first heading) [{data['words_before_first_heading']} words]")
    print_list("Headings and words under each", rows)
    rows = []
    for control in data["controls"]:
        if control["region"] == "body":
            flag = "  VAGUE" if control["vague"] else ""
            rows.append(f"{control['kind']}: {short(control['label'], 80) or '(no words)'} -> {short(control['target'], 80)}{flag}")
    print_list("Buttons and links in the page body", rows)
    for region in ("menu", "footer"):
        labels = [short(c["label"], 40) or "(no words)" for c in data["controls"] if c["region"] == region]
        if labels:
            print(f"\n{region.capitalize()}: " + " | ".join(labels[:LIST_LIMIT]))
    print_list(
        "Labels used more than once",
        [f"{short(r['label'], 80)}: {r['uses']} uses, {r['targets']} target(s)" for r in data["repeated_labels"]],
    )
    print_list("Vague labels", [short(label, 80) for label in data["vague_labels"]])
    rows = []
    for field in data["fields"]:
        extra = "" if field["label_from"] == "label" else f", {field['label_from'].upper()}"
        need = "required" if field["required"] else "not marked required"
        rows.append(f"form {field['form']}: {short(field['label'], 80) or '(none)'} ({field['type']}, {need}{extra})")
    print_list("Form fields", rows)
    print_list("Pre-ticked checkboxes", [short(label) for label in data["pre_ticked"]])
    print_list("Countdown or scarcity text", [f"{p['why']}: {p['text']}" for p in data["pressure_text"]])
    print_list(
        "Number claims with no source nearby (check, not wrong)",
        [f"check ({c['kind']}): {c['text']}" for c in data["claims_to_check"]],
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print what a page says. Judges nothing, changes nothing.")
    parser.add_argument("source", help="a saved HTML file, or an http(s) URL")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        html, base = read_source(args.source)
        data = build_outline(html, base)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=True))
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print_outline(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
