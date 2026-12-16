#!/usr/bin/env python3
"""Check public web pages before and after a launch. Reads only: it never submits a form.

Prints JSON with one line per check: pass, fail, warn (look at it) or unknown (could not check).
Exit codes: 0 no failure, 1 at least one failure, 2 wrong input, 3 the checker itself broke (says nothing
about the site), 4 no page loaded.
It reads the HTML the server sends. Content added later by scripts needs the browser part of the skill.
"""
from __future__ import annotations

import argparse
import json
import re
import socket
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
import zlib
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urldefrag, urljoin, urlsplit

AGENT = "Mozilla/5.0 (compatible; site-check/1.0)"
MAX = 5_000_000
LOCAL_HOST = re.compile(r"(?:.+\.)?(?:localhost|local)|127\.[\d.]+|0\.0\.0\.0|::1", re.I)
TEST_LABEL = re.compile(r"(?:test|testing)\d*|(?:.*-)?(?:staging|stage|preview|dev|uat|qa)\d*(?:-.*)?", re.I)
MAYBE_LABEL = re.compile(r"(?:.*-)?(?:test|testing)\d*(?:-.*)?", re.I)  # such as speed-test.example.com
PREVIEW_HOSTS = (".vercel.app", ".netlify.app", ".pages.dev", ".ngrok.io", ".ngrok-free.app", ".trycloudflare.com")
FILLER = re.compile(r"lorem ipsum|(?-i:\b(?:TODO|TBD|FIXME)\b)|your (?:text|company|headline) here|\{\{\s*\w+", re.I)
VOID = {"img", "meta", "link", "input", "br", "hr", "source", "area", "base", "col", "embed", "track", "wbr"}


class Stop(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(Stop)


def join(base, link):
    """A full address, or "" when the link cannot be read as one (such as http://[::1)."""
    try:
        full = urljoin(base, link)
        parts = urlsplit(full)
        parts.hostname, parts.port
        return full
    except ValueError:
        return ""


def body_of(answer, seconds):
    """Read the page, but stop when a slow server takes too long in total. Unpacks gzip."""
    until, parts, size = time.monotonic() + seconds, [], 0
    while size < MAX:
        part = answer.read1(65536)
        if not part:
            break
        parts.append(part)
        size += len(part)
        if time.monotonic() > until:
            raise TimeoutError(f"still loading after {seconds} seconds")
    body = b"".join(parts)
    if body[:2] == b"\x1f\x8b":
        try:
            body = zlib.decompressobj(31).decompress(body, MAX)
        except zlib.error:
            pass
    return body


def all_headers(message):
    """Lower-case names. A header that is sent twice keeps both values, one per line."""
    out = {}
    for key, value in message.items():
        out[key.lower()] = out[key.lower()] + "\n" + value if key.lower() in out else value
    return out


def fetch(url, method="GET", timeout=20):
    """Like _fetch, but with a limit on the total time, also for a server that sends single letters."""
    box = []
    work = threading.Thread(target=lambda: box.append(_fetch(url, method, timeout)), daemon=True)
    work.start()
    work.join(timeout * 2)
    return box[0] if box else {"status": None, "url": url, "headers": {}, "body": b"", "hops": [],
                               "error": f"no complete answer after {timeout * 2} seconds"}


def _fetch(url, method, timeout):
    """Follow redirects by hand. Returns status, final url, headers, body, hops, error."""
    hops = []
    for _ in range(8):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https"):
            return {"status": None, "url": url, "headers": {}, "body": b"", "hops": hops,
                    "error": f"{parts.scheme or 'no'} address"}
        safe = parts._replace(path=quote(parts.path, safe="/%:@!$&'()*+,;=~-._"),
                              query=quote(parts.query, safe="=&%/:?@!$'()*+,;~-._[]"), fragment="").geturl()
        req = urllib.request.Request(safe, method=method, headers={"User-Agent": AGENT, "Accept": "*/*"})
        try:
            with OPENER.open(req, timeout=timeout) as r:
                return {"status": r.status, "url": url, "headers": all_headers(r.headers),
                        "body": body_of(r, timeout) if method == "GET" else b"", "hops": hops, "error": None}
        except urllib.error.HTTPError as e:
            where = e.headers.get("Location")
            if e.code in (301, 302, 303, 307, 308) and where:
                hops.append([e.code, url])
                url = join(url, where)
                continue
            return {"status": e.code, "url": url, "headers": all_headers(e.headers),
                    "body": b"", "hops": hops, "error": None}
        except Exception as e:  # network, certificate, or a malformed address
            why = getattr(e, "reason", e)
            no_site = isinstance(why, socket.gaierror) and why.errno in (
                socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME))
            return {"status": None, "url": url, "headers": {}, "body": b"", "hops": hops,
                    "error": "no such website" if no_site else str(why)[:160]}
    return {"status": None, "url": url, "headers": {}, "body": b"", "hops": hops, "error": "more than 8 redirects"}


class Page(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.lang, self.title, self.meta = base, None, None, {}
        self.robots = []
        self.canonical, self.icons, self.heads, self.images, self.links = [], [], [], [], []
        self.assets, self.ids, self.schema, self.forms, self.labels = [], set(), [], [], set()
        self.text, self.stack, self.open, self.grab, self.form = [], [], Counter(), None, None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        names = {k for k, _ in attrs}
        inside_svg = self.open["svg"] > 0
        if tag not in VOID:
            self.stack.append(tag)
            self.open[tag] += 1
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "base" and a.get("href"):
            self.base = join(self.base, a["href"]) or self.base
        elif tag == "title" and self.title is None and not inside_svg:
            self.title, self.grab = "", "title"
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key in ("robots", "googlebot"):
                self.robots.append([key, a.get("content", "")])
            if key and key not in self.meta:
                self.meta[key] = a.get("content", "").strip()
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel:
                self.canonical.append(a.get("href", ""))
            if "icon" in rel:
                self.icons.append(a.get("href", ""))
            if "stylesheet" in rel:
                self.assets.append(a.get("href", ""))
        elif re.fullmatch(r"h[1-6]", tag):
            self.heads.append([int(tag[1]), ""])
            self.grab = tag
        elif tag == "img":
            self.images.append({"src": a.get("src", ""), "alt": a.get("alt") if "alt" in names else None})
            if self.grab and self.grab.startswith("h") and self.heads:
                self.heads[-1][1] += a.get("alt", "")
        elif tag == "a" and "href" in names:
            self.links.append(a["href"].strip())
        elif tag in ("script", "iframe", "source", "video", "audio", "embed", "track") and a.get("src"):
            self.assets.append(a["src"])
        if tag in ("img", "source") and a.get("srcset"):
            self.assets += [x.lstrip(",") for x, _ in re.findall(r"(\S*[^,\s])(\s+[\d.]+[wxh])?", a["srcset"])]
        if tag == "video" and a.get("poster"):
            self.assets.append(a["poster"])
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.schema.append("")
            self.grab = "schema"
        if tag == "form":
            self.form = {"action": a.get("action", ""), "method": a.get("method", "get").lower(), "fields": []}
            self.forms.append(self.form)
        if tag == "label" and a.get("for"):
            self.labels.add(a["for"])
        if tag in ("input", "select", "textarea") and self.form is not None and \
                a.get("type", "").lower() not in ("hidden", "submit", "button", "reset", "image"):
            self.form["fields"].append({"name": a.get("name") or a.get("id") or tag, "id": a.get("id"), "named": bool(
                a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or self.open["label"] > 0)})

    def handle_endtag(self, tag):
        while self.open[tag]:
            last = self.stack.pop()
            self.open[last] -= 1
            if last == tag:
                break
        if self.grab == tag or (tag == "script" and self.grab == "schema"):
            self.grab = None
        if tag == "form":
            self.form = None

    def handle_data(self, data):
        if self.grab == "title":
            self.title += data
        elif self.grab == "schema":
            self.schema[-1] += data
        elif self.grab and self.heads:
            self.heads[-1][1] += data
        if data.strip() and not any(self.open[t] for t in ("script", "style", "template", "code", "pre", "title")):
            self.text.append(data.strip())


def image_size(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) > 24:
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            if b[i + 1] == 0xFF or 0xD0 <= b[i + 1] <= 0xD9 or b[i + 1] == 1:
                i += 2 if b[i + 1] != 0xFF else 1
                continue
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def types_in(data):
    if isinstance(data, list):
        return [t for d in data for t in types_in(d)]
    if not isinstance(data, dict):
        return []
    own = data.get("@type", [])
    return (own if isinstance(own, list) else [own]) + types_in(data.get("@graph", []))


def probe(url):
    """Ask for the headers first. Some servers refuse that, so ask for the page before calling it broken."""
    got = fetch(url, "HEAD", 15)
    if got["status"] is None or got["status"] >= 400:
        got = fetch(url, "GET", 20)
    return got


def check_links(urls, site):
    """(broken, not sure). Another site that answers 503 or 999 to a script can be fine for people."""
    bad, unsure = [], []
    with ThreadPoolExecutor(5) as pool:
        for url, got in zip(urls, pool.map(probe, urls)):
            status, error = got["status"], got["error"]
            if status in (404, 410) or error == "no such website" or \
                    (500 <= (status or 0) < 600 and host(url) == site):
                bad.append(f"{status or error} {url}")
            elif status is None or status >= 400:
                unsure.append(f"{status or error} {url}")
    return bad, unsure


class Report:
    def __init__(self):
        self.rows = []

    def add(self, where, check, result, found=None, want=None):
        row = {"where": where, "check": check, "result": result}
        if found not in (None, "", []):
            row["found"] = found
        if want and result != "pass":
            row["want"] = want
        self.rows.append(row)

    def test(self, where, check, ok, found=None, want=None, miss="fail"):
        self.add(where, check, "pass" if ok else miss, found, want)


def host(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def test_address(url, site):
    """"sure" for a local or own test address, "maybe" for a name like dev.other.com, else None."""
    name = (urlsplit(url).hostname or "").lower().rstrip(".")
    if LOCAL_HOST.fullmatch(name):
        return "sure"
    own = owner(name)
    labels = name.removesuffix(own).split(".")
    if any(TEST_LABEL.fullmatch(x) for x in labels):
        return "sure" if own == owner(host(site)) else "maybe"
    return "maybe" if name.endswith(PREVIEW_HOSTS) or any(MAYBE_LABEL.fullmatch(x) for x in labels) else None


def owner(name):
    """The part of a host name that somebody registers: other.com, or other.co.uk."""
    labels = name.split(".")
    two = len(labels) > 2 and len(labels[-1]) == 2 and re.fullmatch(r"com?|org?|net?|gov?|ac|edu|gob|nom", labels[-2])
    return ".".join(labels[-3 if two else -2:])


def hidden_by(metas, header):
    """The robots rules that keep this page out of search for everyone or for Google."""
    found = []
    lines = [(None if name == "robots" else name, text) for name, text in metas]
    lines += [(None, text) for text in (header or "").split("\n")]
    for agent, text in lines:
        for word in text.lower().split(","):
            name, colon, rest = word.partition(":")
            if colon and re.fullmatch(r"\s*[a-z][\w*-]*\s*", name) and \
                    not re.match(r"\s*(max-|unavailable_after)", name):
                agent, word = name.strip(), rest
            if ":" not in word and {"noindex", "none"} & set(word.split()) and agent in (None, "googlebot"):
                found.append(text.strip())
    return list(dict.fromkeys(found))


def decode(body, kind):
    """Use the charset from the header, then the one in the page, then utf-8."""
    if body[:3] == b"\xef\xbb\xbf":
        return body.decode("utf-8-sig", "replace")
    found = re.search(r"charset=[\"']?([\w-]+)", kind, re.I)
    inside = re.search(rb"<meta[^>]+charset\s*=\s*[\"']?\s*([\w-]+)", body[:1024], re.I)
    name = found[1] if found else inside[1].decode("ascii", "replace") if inside else "utf-8"
    try:
        return body.decode(name, "replace")
    except (LookupError, ValueError):
        return body.decode("utf-8", "replace")


def robots_rules(text):
    """{agent: [(allow?, path pattern)]} with lower-case agent names."""
    groups, agents, rules = {}, [], False
    for line in text.lstrip("\ufeff").splitlines():
        key, _, value = line.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            agents = [value.lower()] if rules else agents + [value.lower()]
            rules = False
            groups.setdefault(value.lower(), [])
        elif key in ("allow", "disallow"):
            rules = True
            if value:
                for agent in agents:
                    groups[agent].append((key == "allow", value))
    return groups


def robots_block(groups, url):
    """Which of everyone (*) and Googlebot may not read this page. The longest matching rule wins."""
    parts = urlsplit(url)
    path = unquote(parts.path or "/") + ("?" + parts.query if parts.query else "")
    out = []
    for agent in ("*", "googlebot"):
        best = (-1, True)
        for allow, rule in groups.get(agent, []):
            rule = unquote(rule)
            pattern = re.sub(r"(?:\\\*)+", ".*", re.escape(rule.removesuffix("$"))) + ("$" if rule.endswith("$") else "")
            if re.match(pattern, path, re.S):
                best = max(best, (len(rule), allow))
        if not best[1]:
            out.append(agent)
    return out


def check_page(rep, url, opts):
    got = fetch(url)
    where = url
    if got["status"] is None:
        rep.add(where, "page loads", "fail", got["error"], "an answer from the server")
        return None
    kind = got["headers"].get("content-type", "")
    rep.test(where, "page loads", got["status"] == 200, f"{got['status']} {got['url']}", "200")
    if got["status"] != 200 or "html" not in kind:
        if got["status"] == 200:
            rep.add(where, "is a web page", "fail", kind, "text/html")
        return None
    final = got["url"]
    if host(final) not in (host(url), None if opts.preview else opts.domain):
        own = owner(host(final)) == owner(host(url)) and test_address(final, url) is None
        rep.add(where, "stays on the same site", "warn" if own else "fail", f"sent on to {final}", f"a page on {host(url)}")
    p = Page(final)
    try:
        p.feed(decode(got["body"], kind))
    except (AssertionError, ValueError) as e:
        rep.add(where, "HTML can be read to the end", "unknown", str(e)[:100], "valid HTML. Checks below cover the first part only")
    if len(got["hops"]) > 1:
        rep.add(where, "redirects", "warn", [f"{c} {u}" for c, u in got["hops"]], "one step at most")
    words = len(" ".join(p.text).split())
    if words < 30:
        rep.add(where, "text in the HTML", "warn", f"{words} words",
                "more text. The page may be built by scripts: use the browser part for every check below")
    title = " ".join((p.title or "").split())
    rep.test(where, "title", bool(title), title, "a title")
    if title and not 30 <= len(title) <= 60:
        rep.add(where, "title length", "warn", len(title), "about 30 to 60 characters")
    desc = p.meta.get("description", "")
    rep.test(where, "description", bool(desc), f"{len(desc)} characters" if desc else None, "a description", "warn")
    if desc and not 70 <= len(desc) <= 160:
        rep.add(where, "description length", "warn", len(desc), "about 120 to 160 characters")
    hidden = hidden_by(p.robots, got["headers"].get("x-robots-tag"))
    if opts.preview:
        rep.test(where, "hidden from search (preview)", bool(hidden), hidden, "noindex while it is a preview", "warn")
    else:
        rep.test(where, "open to search", not hidden, hidden, "no noindex on a live page")
    want_host = opts.domain or host(url)
    if not p.canonical:
        rep.add(where, "canonical address", "warn", None, "one canonical link")
    else:
        full = join(final, p.canonical[0])
        good = len(p.canonical) == 1 and host(full) == want_host
        rep.test(where, "canonical address", good, p.canonical, f"one link on {want_host}")
        if good and opts.domain is None and urldefrag(full)[0].rstrip("/") != urldefrag(final)[0].rstrip("/"):
            rep.add(where, "canonical points to another page", "warn", full, "the page itself, unless planned")
    ones = [t.strip() for n, t in p.heads if n == 1]
    rep.test(where, "one main heading", len(ones) == 1 and bool(ones[0]), ones or "none", "exactly one h1 with text",
             "fail" if not ones else "warn")
    jumps = [f"h{a[0]} to h{b[0]}: {' '.join(b[1].split())[:50]}" for a, b in zip(p.heads, p.heads[1:]) if b[0] > a[0] + 1]
    if jumps:
        rep.add(where, "heading order", "warn", jumps[:5], "no skipped level")
    rep.test(where, "language set", bool(p.lang), p.lang, "lang on the html tag")
    rep.test(where, "phone layout tag", "width=device-width" in p.meta.get("viewport", "").replace(" ", ""),
             p.meta.get("viewport"), "a viewport tag with width=device-width")
    no_alt = [i["src"][:100] for i in p.images if i["alt"] is None]
    rep.test(where, "image descriptions", not no_alt, no_alt[:10] or f"{len(p.images)} images",
             "alt on every image. Empty alt is right for decoration")
    miss = [k for k in ("og:title", "og:description", "og:image", "twitter:card") if not p.meta.get(k)]
    rep.test(where, "share preview tags", not miss, {"missing": miss} if miss else None, "all four", "warn")
    share = p.meta.get("og:image")
    if share:
        if not re.match(r"https?://", share, re.I):
            rep.add(where, "share image address", "fail", share, "a full https address")
        pic = fetch(join(final, share))
        ok = pic["status"] == 200 and pic["headers"].get("content-type", "").startswith("image/")
        size = image_size(pic["body"]) if ok else None
        rep.test(where, "share image loads", ok, f"{pic['status'] or pic['error']} {pic['headers'].get('content-type', '')} "
                 f"{'x'.join(map(str, size)) if size else ''}".strip(), "200 and an image")
        if size and size[0] < 600:
            rep.add(where, "share image size", "warn", "x".join(map(str, size)), "about 1200x630")
    broken, kinds = 0, []
    for block in p.schema:
        try:
            kinds += types_in(json.loads(block))
        except (ValueError, RecursionError):
            broken += 1
    if p.schema:
        rep.test(where, "structured data parses", not broken, {"types": kinds, "broken blocks": broken}, "valid JSON")
    if final.startswith("https"):
        plain = [x for x in p.assets + [i["src"] for i in p.images] if join(p.base, x).lower().startswith("http://")]
        rep.test(where, "everything over https", not plain, plain[:5], "no http:// files")
    filler = sorted({m.group(0) for t in p.text for m in FILLER.finditer(t)})
    rep.test(where, "no leftover filler text", not filler, filler, "real text", "warn")
    real = [x for x in p.links if x and not re.match(r"(mailto|tel|sms|javascript|data):", x, re.I)]
    full = [x for x in (join(p.base, x) for x in real) if x]
    odd = sorted({x[:100] for x in real if not join(p.base, x)})
    if odd:
        rep.add(where, "links that cannot be read", "fail", odd[:5], "a correct web address")
    parts = [x for x in (join(p.base, x) for x in p.assets + [i["src"] for i in p.images]
                         + [f["action"] for f in p.forms] + [share or ""] if x) if x]
    if not LOCAL_HOST.fullmatch(urlsplit(final).hostname or ""):
        mine = opts.domain and "https://" + opts.domain or final
        kinds = {x: test_address(x, mine) for x in full + parts}
        kinds = {x: k for x, k in kinds.items() if host(x) != host(final)}  # a preview may use its own address
        sure, maybe = (sorted(x for x in kinds if kinds[x] == k) for k in ("sure", "maybe"))
        rep.test(where, "nothing on test sites", not sure, sure[:5], "live addresses")
        if maybe:
            rep.add(where, "addresses that look like test sites", "warn", maybe[:5], "a look. Some real sites have such names")
    dead = [x for x in p.links if x in ("", "#") or x.lower().startswith("javascript:")]
    if dead:
        rep.add(where, "links that go nowhere", "warn", len(dead), "a real address, or a button")
    here = urldefrag(final)[0]
    lost = sorted({urldefrag(x)[1] for x in full if urldefrag(x)[0] == here and urldefrag(x)[1]}
                  - p.ids - {"top"})
    if lost:
        rep.add(where, "jump links", "warn", lost[:10], "a matching id on the page")
    for n, form in enumerate(p.forms, 1):
        bare = [f["name"] for f in form["fields"] if not f["named"] and f["id"] not in p.labels]
        rep.test(where, f"form {n} labels", not bare, {"no label": bare} if bare else None, "a label on every field", "warn")
        if final.startswith("https") and join(final, form["action"]).lower().startswith("http://"):
            rep.add(where, f"form {n} target", "fail", form["action"], "https")
    return {"url": final, "title": title, "description": desc, "canonical": p.canonical[:1], "h1": ones[:1],
            "links": list(dict.fromkeys(urldefrag(x)[0] for x in full)), "icons": p.icons, "headers": got["headers"]}


def sitemap(body):
    """(is it a list of sitemaps, addresses). Empty when it is not a plain sitemap."""
    try:
        if re.search(rb"<!(DOCTYPE|ENTITY)", body[:2000], re.I):
            return False, []
        tree = ET.fromstring(body)
    except (ET.ParseError, ValueError, LookupError):
        return False, []
    found = [e.text.strip() for e in tree.iter() if e.tag.rpartition("}")[2] == "loc" and e.text and "image" not in e.tag]
    return tree.tag.endswith("sitemapindex"), [u for u in found if join("", u)]


def check_site(rep, page, opts):
    root = "{0.scheme}://{0.netloc}".format(urlsplit(page["url"]))
    head = page["headers"]
    if root.startswith("https") and urlsplit(root).port is None:
        plain = probe("http" + root[5:] + "/")
        rep.test(root, "http goes to https", plain["url"].startswith("https"), plain["url"], "a redirect",
                 "fail" if plain["status"] else "unknown")
        rep.test(root, "HSTS header", "strict-transport-security" in head, None, "strict-transport-security", "warn")
    rep.test(root, "nosniff header", "nosniff" in head.get("x-content-type-options", "").lower(), None,
             "x-content-type-options: nosniff", "warn")
    rep.test(root, "framing header", "x-frame-options" in head or "frame-ancestors" in head.get("content-security-policy", ""),
             None, "x-frame-options, or frame-ancestors in the content policy", "warn")
    gone = fetch(f"{root}/no-such-page-{int(time.time())}")
    if gone["status"] is None:
        rep.add(root, "missing page answers 404", "unknown", gone["error"])
    else:
        rep.test(root, "missing page answers 404", gone["status"] in (404, 410), gone["status"], "404")
    icon = join(page["url"], page["icons"][0]) if page["icons"] else root + "/favicon.ico"
    if not icon.startswith("data:"):
        status = probe(icon)["status"]
        rep.test(root, "browser tab icon", status == 200, f"{status} {icon}", "an icon that loads", "warn")
    robots = fetch(root + "/robots.txt")
    text = robots["body"].decode("utf-8-sig", "replace") if robots["status"] == 200 and \
        not robots["body"].lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<") else ""
    if not text:
        rep.add(root, "robots.txt", "warn", robots["status"] or robots["error"], "a text file")
    listed = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", text)
    site = listed[0] if listed else root + "/sitemap.xml"
    # A preview often names the sitemap of the live site. Read the preview's own copy.
    near = lambda u: root + urlsplit(u)._replace(scheme="", netloc="").geturl() if opts.preview else u  # noqa: E731
    got = fetch(near(join(root, site)))
    index, urls = sitemap(got["body"])
    note = got["url"]
    if index:
        parts, urls = urls, []
        for part in parts[:10]:
            urls += sitemap(fetch(near(part))["body"])[1]
        note += f" ({min(len(parts), 10)} of its {len(parts)} parts read)"
    rep.test(root, "sitemap", bool(urls), f"{len(urls)} pages in {note}" if urls else got["status"] or got["error"],
             "a sitemap with pages", "warn")
    if urls:
        want = opts.domain or host(root)
        off = [u for u in urls if host(u) != want]
        rep.test(root, "sitemap addresses", not off, off[:3], f"all on {want}")
    return urls, robots_rules(text)


def compare(old, new):
    """What got worse, what got better, and which page facts changed."""
    key = lambda r: (r["where"].split("://")[-1].partition("/")[2] or "/", r["check"])  # noqa: E731
    was, now = {key(r): r["result"] for r in old["checks"]}, {key(r): r["result"] for r in new["checks"]}
    rank = {"pass": 0, "unknown": 1, "warn": 2, "fail": 3}
    out = {"worse": [], "better": [], "not checked now": [], "page facts changed": []}
    loaded = {path for (path, check), r in now.items() if check == "page loads" and r == "pass"}
    if loaded and now.get(("/", "page loads"), "pass") == "pass":
        loaded.add("/")  # checks of the whole site are listed under its front page
    for k in sorted(set(was) | set(now)):
        a, b = was.get(k, "pass"), now.get(k)
        if b is None:
            if a == "pass" or k[0] not in loaded:
                out["not checked now"].append(" ".join(k))
            else:
                out["better"].append(f"{' '.join(k)}: {a} to no finding")
        elif rank[a] != rank[b]:
            out["worse" if rank[b] > rank[a] else "better"].append(f"{' '.join(k)}: {a} to {b}")
    path = lambda u: (urlsplit(u).path or "/") + ("?" + urlsplit(u).query if urlsplit(u).query else "")  # noqa: E731
    before = {path(p["url"]): p for p in old["pages"]}
    for p in new["pages"]:
        for f in ("title", "description", "canonical", "h1"):
            a = before.get(path(p["url"]), p)
            if a[f] != p[f]:
                out["page facts changed"].append({"page": path(p["url"]), "what": f, "before": a[f], "now": p[f]})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", nargs="+", help="one or more pages of one site")
    ap.add_argument("--from-sitemap", type=int, default=0, metavar="N", help="also check the first N sitemap pages")
    ap.add_argument("--links", type=int, default=30, help="how many links to try (default 30, 0 for none)")
    ap.add_argument("--domain", help="the final domain, when you check a preview address")
    ap.add_argument("--preview", action="store_true", help="the page is a preview and should stay out of search")
    ap.add_argument("--save", metavar="FILE", help="also write the result to this file")
    ap.add_argument("--against", metavar="FILE", help="compare with a saved result")
    ap.add_argument("--problems", action="store_true", help="leave the passed checks out of the printed list")
    a = ap.parse_args()
    for u in a.url:
        if not join("", u) or urlsplit(u).scheme not in ("http", "https") or not urlsplit(u).hostname:
            ap.error(f"{u!r} is not a web address that starts with https://")
    if len({host(u) for u in a.url}) > 1:
        ap.error("check one site at a time")
    if a.domain:
        name = urlsplit(join("", a.domain if "//" in a.domain else "//" + a.domain)).hostname or ""
        if "." not in name:
            ap.error(f"--domain {a.domain!r} is not a domain such as example.com")
        a.domain = name.removeprefix("www.")
    if a.save and (Path(a.save).is_dir() or not Path(a.save).absolute().parent.is_dir()):
        ap.error(f"cannot write {a.save}: the folder does not exist")
    old = None
    if a.against:
        try:
            with open(a.against, encoding="utf-8") as f:
                old = json.load(f)
            old["checks"], old["pages"]
        except (OSError, ValueError, KeyError, TypeError) as e:
            ap.error(f"cannot use {a.against}: {e}")
    rep, pages = Report(), []
    for u in dict.fromkeys(a.url):
        pages.append(check_page(rep, u, a))
    first = next((p for p in pages if p), None)
    tried = 0
    if first:
        urls, robots = check_site(rep, first, a)
        seen = {p["url"].rstrip("/") for p in pages if p}
        here = urlsplit(first["url"])
        if a.domain:  # a preview often lists the final addresses: read the same pages here
            urls = [urlsplit(u)._replace(scheme=here.scheme, netloc=here.netloc).geturl() if host(u) == a.domain else u
                    for u in urls]
        extra = [u for u in dict.fromkeys(urls) if u.rstrip("/") not in seen and host(u) == host(first["url"])]
        extra = extra[:a.from_sitemap]
        if a.from_sitemap and urls and not extra and not any(u.rstrip("/") in seen for u in urls):
            rep.add(first["url"], "pages from the sitemap", "warn", "none checked: they are all on another address",
                    "name the final domain with --domain, or list the pages")
        pages += [check_page(rep, u, a) for u in extra]
        shut = {}
        for p in pages:
            for agent in robots_block(robots, p["url"]) if p else []:
                shut.setdefault("everyone" if agent == "*" else "Google", []).append(p["url"])
        root = "{0.scheme}://{0.netloc}".format(urlsplit(first["url"]))
        if a.preview:
            rep.add(root, "robots.txt lets search in (preview)", "pass", {"blocked for": shut} if shut else "open")
        else:
            rep.test(root, "robots.txt lets search in", not shut, {"blocked for": shut} if shut else None,
                     "no checked page blocked")
        every = list(dict.fromkeys(x for p in pages if p for x in p["links"] if x.startswith("http")))
        mine = [x for x in every if host(x) == host(first["url"])]
        other = [x for x in every if host(x) != host(first["url"])]
        take = (mine + other)[:a.links] if len(mine) < a.links * 2 // 3 or not other else \
            mine[:a.links - min(len(other), a.links // 3)] + other[:a.links // 3]
        tried = len(take)
        if take:
            bad, unsure = check_links(take, host(first["url"]))
            rep.test(first["url"], "links work", not bad, bad or f"{tried} of {len(every)} tried", "no 404, server error or dead website")
            if unsure:
                rep.add(first["url"], "links that refused the check", "unknown", unsure[:10], "open them in the browser")
        titles = [p["title"] for p in pages if p and p["title"]]
        same = sorted({t for t in titles if titles.count(t) > 1})
        if same:
            rep.add(first["url"], "same title on several pages", "warn", same, "one title per page")
    count = {r: sum(x["result"] == r for x in rep.rows) for r in ("pass", "fail", "warn", "unknown")}
    out = {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "summary": count,
           "checks": rep.rows, "pages": [{k: p[k] for k in ("url", "title", "description", "canonical", "h1")} for p in pages if p],
           "links_tried": tried,
           "not_covered": ["content built by scripts", "layout on phone and desktop", "console errors",
                           "form sending", "speed", "colour contrast"]}
    if a.save:
        with open(a.save, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
    shown = dict(out)
    if a.problems:
        shown["checks"] = [r for r in rep.rows if r["result"] != "pass"]
    if old:
        shown["compared"] = compare(old, out)
    print(json.dumps(shown, indent=1, ensure_ascii=False))
    if not first:
        return 4
    return 1 if count["fail"] else 0


def run():
    try:
        return main()
    except Exception as e:  # a crash must not look like "the site has a failure"
        print(f"The checker broke: {type(e).__name__}: {str(e)[:200]}. This says nothing about the site.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(run())
