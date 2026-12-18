#!/usr/bin/env python3
"""Public-signal SEO baseline. Python 3 standard library only, GET requests only, no JavaScript.

Usage: python3 scripts/seo_baseline.py https://site [--sample N] [--json OUT]
       [--page /path]... [--expect "text"]... [--preview production-host]

Exit 0: measured (read the findings). Exit 1: measured, but the --json file could not be written.
Exit 2: nothing was measured (home page unreachable, or wrong input)."""
import argparse
import html
import json
import re
import secrets
import sys
import time
import urllib.error
import urllib.request
import zlib
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

UA = "SEOBaselineBot/1.1 (public-signal audit; owner-run)"
ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"   # some sites send Markdown to */*
TIMEOUT = 15            # seconds without any answer
TOTAL_SECONDS = 45      # seconds for one address, however slowly it drips
PAGE_BYTES = 5_000_000
SITEMAP_BYTES = 52_428_800   # the size limit of the sitemap format
MAX_HOPS = 10
MAX_SITEMAPS = 60
MAX_URLS = 50_000
SEARCH = ["Googlebot", "Bingbot"]
CITATION = ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"]
ON_REQUEST = ["ChatGPT-User", "Claude-User", "Perplexity-User"]   # opens a page because a person asked
TRAINING = ["GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended", "CCBot"]
BOTS = SEARCH + CITATION + ON_REQUEST + TRAINING
ORDER = ["Critical", "High", "Medium", "Low"]
BLOCK_TAGS = set("address article aside blockquote br button dd div dl dt figcaption figure footer form h1 h2 h3 h4 h5 "
                 "h6 header hr img input li main nav ol option p pre section select table tbody td tfoot th thead "
                 "tr ul title body".split())


# ---------- addresses ----------

def host_of(url):
    """Host with port, lower case, default port removed."""
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    return host if p.port in (None, {"http": 80, "https": 443}.get(p.scheme)) else "%s:%d" % (host, p.port)


def bare(host):
    return host[4:] if host.startswith("www.") else host


def ascii_url(url):
    """Make an address safe to send: no fragment, spaces and non-ASCII letters encoded."""
    p = urlsplit(url.strip())
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("not an http or https address")
    if p.username or p.password:
        raise ValueError("address contains a login")
    host = p.hostname if p.hostname.isascii() else p.hostname.encode("idna").decode()
    host = "[%s]" % host if ":" in host else host
    if p.port is not None:
        host += ":%d" % p.port
    safe = "/%:@!$&'()*+,;=~?"
    return urlunsplit((p.scheme, host, quote(p.path, safe=safe) or "/", quote(p.query, safe=safe), ""))


def same_page(a, b):
    """Same address, ignoring upper case in the host, a default port, a fragment and a last slash."""
    def key(u):
        p = urlsplit(ascii_url(u))
        return p.scheme, host_of(u), p.path.rstrip("/"), p.query
    try:
        return key(a) == key(b)
    except ValueError:
        return False


# ---------- fetching ----------

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class Answer:
    """status (None when nothing came back), url, hops, headers, raw, error, loop, cut."""

    def __init__(self, url):
        self.status, self.url, self.hops, self.headers = None, url, [], {}
        self.raw, self.error, self.loop, self.cut = b"", None, False, False

    def header(self, name):
        return (self.headers.get(name) or "") if self.headers else ""

    @property
    def kind(self):
        return self.header("Content-Type").split(";")[0].strip().lower()

    @property
    def text(self):
        raw = self.raw
        if raw.startswith(b"\xef\xbb\xbf"):
            return raw[3:].decode("utf-8", "replace")
        m = re.search(r"charset\s*=\s*[\"']?([\w-]+)", self.header("Content-Type"), re.I) or \
            re.search(r"<meta[^>]{0,200}charset\s*=\s*[\"']?([\w-]+)", raw[:2048].decode("latin-1"), re.I)
        try:
            return raw.decode(m.group(1) if m else "utf-8", "replace")
        except LookupError:
            return raw.decode("utf-8", "replace")

    @property
    def is_html(self):
        return "html" in self.kind or bool(re.match(rb"\s*<(!doctype\s+html|html|head|body)\b", self.raw[:500], re.I))


def unzip(raw, limit):
    out, d = b"", zlib.decompressobj(47)     # 47: gzip or zlib, whichever it is
    out = d.decompress(raw, limit + 1)
    return out[:limit], len(out) > limit


def read_body(resp, limit, deadline):
    chunks, size = [], 0
    while size <= limit:
        if time.monotonic() > deadline:
            raise TimeoutError("answer took longer than %d seconds" % TOTAL_SECONDS)
        chunk = resp.read1(65536)
        if not chunk:
            break
        chunks.append(chunk)
        size += len(chunk)
    raw = b"".join(chunks)
    promised = resp.headers.get("Content-Length") or ""
    if promised.isdigit() and size < min(int(promised), limit):
        raise ConnectionError("answer was cut off")
    if (resp.headers.get("Content-Encoding") or "").lower() in ("gzip", "x-gzip", "deflate"):
        return unzip(raw, limit)
    return raw[:limit], size > limit


def fetch(url, limit=PAGE_BYTES):
    """GET one address and follow its redirects by hand. One retry after a network error. Never raises."""
    got = Answer(url)
    opener = urllib.request.build_opener(NoRedirect)
    seen = set()
    while True:
        for attempt in (0, 1):
            got.error = None
            try:
                got.url = ascii_url(got.url)
                req = urllib.request.Request(got.url, headers={"User-Agent": UA, "Accept": ACCEPT}, method="GET")
                deadline = time.monotonic() + TOTAL_SECONDS
                try:
                    resp = opener.open(req, timeout=TIMEOUT)
                except urllib.error.HTTPError as e:
                    resp = e
                with resp:
                    got.status, got.headers = resp.getcode(), resp.headers
                    loc = resp.headers.get("Location")
                    moved = got.status in (301, 302, 303, 307, 308) and loc
                    got.raw, got.cut = (b"", False) if moved else read_body(resp, limit, deadline)
                break
            except ValueError as e:
                got.status, got.error = None, str(e)
                return got
            except Exception as e:
                got.error = "%s: %s" % (type(e).__name__, e)
        if got.error or not moved:
            return got
        seen.add(got.url)
        try:
            loc = loc.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
        try:
            target = ascii_url(urljoin(got.url, loc))
        except ValueError as e:
            got.error = "redirects to an address we do not open (%s)" % e
            return got
        got.hops.append([got.status, target])
        if target in seen or len(got.hops) > MAX_HOPS:
            got.loop = target in seen
            got.error = "redirect loop" if got.loop else "more than %d redirects" % MAX_HOPS
            return got
        got.url = target


# ---------- robots.txt ----------

def parse_robots(text):
    """Groups of rules and the Sitemap lines. User-agent names are cut to the name, so Bot/1.0 is Bot."""
    groups, sitemaps, cur, agents_open = [], [], None, False
    for raw in text.lstrip("﻿").splitlines():
        key, colon, value = raw.split("#", 1)[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if not colon:
            continue
        if key == "sitemap" and value:
            sitemaps.append(value)
        elif key == "user-agent":
            if not agents_open:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            name = re.match(r"[A-Za-z_-]+", value)
            cur["agents"].append("*" if value.startswith("*") else name.group(0).lower() if name else "")
            agents_open = True
        elif key in ("allow", "disallow") and cur is not None:
            agents_open = False
            cur["rules"].append((key, value))
    return groups, sitemaps


def encoded(path):
    path = quote(path, safe="/%:@!$&'()*+,;=~?")
    return re.sub(r"%[0-9a-fA-F]{2}", lambda m: m.group(0).upper(), path)


def rule_matches(rule, path):
    """robots.txt pattern: * is any text, $ at the end means the address stops there."""
    ends = rule.endswith("$")
    first, *rest = encoded(rule[:-1] if ends else rule).split("*")
    if not path.startswith(first):
        return False
    pos = len(first)
    if not rest:
        return not ends or pos == len(path)
    last = rest.pop() if ends else None
    for part in rest:
        at = path.find(part, pos)
        if at < 0:
            return False
        pos = at + len(part)
    return last is None or (path.endswith(last) and len(path) - len(last) >= pos)


def allowed(groups, bot, path="/"):
    """The longest matching rule wins; on a tie, Allow wins. A bot with its own group ignores the * group."""
    path = encoded(path)
    chosen = [g for g in groups if bot.lower() in g["agents"]] or [g for g in groups if "*" in g["agents"]]
    best, verdict = -1, True
    for group in chosen:
        for kind, rule in group["rules"]:
            if rule and rule_matches(rule, path) and (len(rule) > best or (len(rule) == best and kind == "allow")):
                best, verdict = len(rule), kind == "allow"
    return verdict


def path_of(url):
    p = urlsplit(url)
    return (p.path or "/") + ("?" + p.query if p.query else "")


# ---------- sitemaps ----------

def read_sitemaps(starts, move):
    """Read sitemaps and the sitemaps they list. `move` maps a production address to the preview."""
    queue, done, urls, files, complete = [(u, 0) for u in starts], set(), {}, [], True
    while queue:
        url, depth = queue.pop(0)
        url = move(url)
        if url in done:
            continue
        if len(done) >= MAX_SITEMAPS:
            complete = False
            break
        done.add(url)
        got = fetch(url, SITEMAP_BYTES)
        raw = got.raw
        entry = {"url": url, "status": got.status, "kind": "unreadable", "urls": 0}
        files.append(entry)
        if got.error or got.status != 200:
            entry["error"] = got.error or "answers %s" % got.status
            continue
        if raw[:2] == b"\x1f\x8b":
            try:
                got.raw, got.cut = unzip(raw, SITEMAP_BYTES)
            except zlib.error as e:
                entry["error"] = "broken gzip file: %s" % e
                continue
        text = re.sub(r"<!--.*?-->", "", got.text, flags=re.S)
        complete = complete and not got.cut
        locs = [html.unescape(re.sub(r"^<!\[CDATA\[|\]\]>$", "", m.strip()).strip())
                for m in re.findall(r"<loc\b[^>]*>(.*?)</loc\s*>", text, re.S | re.I)]
        locs = [urljoin(got.url, u) for u in locs if u]
        if re.search(r"<(\w+:)?sitemapindex\b", text):
            entry.update(kind="index", urls=len(locs))
            if depth < 2:
                queue += [(u, depth + 1) for u in locs]
        elif re.search(r"<(\w+:)?urlset\b", text):
            entry.update(kind="sitemap", urls=len(locs))
            urls.update(dict.fromkeys(locs))
        elif "<" not in text and re.match(r"\s*https?://", text):
            locs = [u for u in text.split() if u.startswith("http")]
            entry.update(kind="text", urls=len(locs))
            urls.update(dict.fromkeys(locs))
        else:
            entry["error"] = "is a web page, not a sitemap" if got.is_html else "is not a sitemap"
        if len(urls) > MAX_URLS:
            complete = False
            break
    return list(urls)[:MAX_URLS], files, complete


# ---------- pages ----------

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.in_title, self.titles, self.svg = "", False, 0, 0
        self.meta_desc, self.canonicals, self.robots, self.base = None, [], [], None
        self.h1, self.ld, self.scripts, self.skip = 0, [], [], None
        self.in_ld, self.words = False, []

    def handle_starttag(self, tag, attrs):
        a = {}
        for k, v in attrs:
            a.setdefault(k, v or "")
        if tag in BLOCK_TAGS:
            self.words.append(" ")
        if tag == "svg":
            self.svg += 1
        elif tag == "title" and not self.svg:
            self.titles += 1
            self.in_title = self.titles == 1
        elif tag == "meta":
            name = a.get("name", "").strip().lower()
            if name == "description" and self.meta_desc is None:
                self.meta_desc = a.get("content", "").strip()
            elif name in ("robots", "googlebot"):
                self.robots.append((name, a.get("content", "")))
        elif tag == "base" and self.base is None and a.get("href"):
            self.base = a["href"]
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonicals.append(a.get("href", "").strip())
        elif tag == "h1":
            self.h1 += 1
        elif tag in ("script", "style", "template"):
            self.skip = self.skip or tag
            if tag == "script":
                self.in_ld = a.get("type", "").split(";")[0].strip().lower() == "application/ld+json"
                (self.ld if self.in_ld else self.scripts).append("")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag == "svg":
            self.svg -= 1

    def handle_endtag(self, tag):
        if tag in BLOCK_TAGS:
            self.words.append(" ")
        if tag == "svg":
            self.svg = max(0, self.svg - 1)
        elif tag == "title":
            self.in_title = False
        if tag == self.skip:
            self.skip = None

    def handle_data(self, data):
        if self.skip == "script":
            blocks = self.ld if self.in_ld else self.scripts
            blocks[-1] += data
        elif self.skip is None:
            if self.in_title:
                self.title += data
            elif not self.svg:
                self.words.append(data)


VALUE_RULES = ("max-snippet", "max-image-preview", "max-video-preview", "unavailable_after")


def hides(text):
    """True when a robots meta value or one X-Robots-Tag line tells Google not to index."""
    agent = None
    for part in text.lower().split(","):
        m = re.match(r"\s*([\w-]+)\s*:(.*)", part, re.S)
        if m and m.group(1) in VALUE_RULES:
            continue
        if m:
            agent, part = m.group(1), m.group(2)
        if agent in (None, "googlebot") and {"noindex", "none"} & set(part.split()):
            return True
    return False


def walk_types(node, out):
    if isinstance(node, list):
        for n in node:
            walk_types(n, out)
    elif isinstance(node, dict):
        t = node.get("@type")
        out.update(x for x in (t if isinstance(t, list) else [t]) if isinstance(x, str))
        for v in node.values():
            walk_types(v, out)


def plain(text):
    """Same words, whatever the tags, quote marks and dashes."""
    text = html.unescape(re.sub(r"<[^>]*>", " ", str(text)))
    return " ".join(re.findall(r"\w+", text.casefold()))


def walk_faq(node, out):
    """Collect (question, start of the answer) from FAQ structured data."""
    if isinstance(node, list):
        for n in node:
            walk_faq(n, out)
    elif isinstance(node, dict):
        kind = node.get("@type")
        if "Question" in (kind if isinstance(kind, list) else [kind]) and node.get("name"):
            answer = node.get("acceptedAnswer")
            answer = answer[0] if isinstance(answer, list) and answer else answer
            text = answer.get("text") if isinstance(answer, dict) else ""
            out.append((str(node["name"]), " ".join(plain(text or "").split()[:8])))
        for v in node.values():
            walk_faq(v, out)


def squash(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def has(needle, text):
    """Find the words, but not 49 inside 149 or 490 or 49.50."""
    n = squash(needle)
    left = r"(?<!\d)(?<!\d[.,])" if n[:1].isdigit() else ""
    right = r"(?![.,]?\d)" if n[-1:].isdigit() else ""
    return re.search(left + re.escape(n) + right, squash(text)) is not None


def where(needle, page, body):
    """text: in the HTML as words. script: only inside a script. code: only in an attribute or tag. missing."""
    if has(needle, "".join(page.words)) or has(needle, page.title):
        return "text"
    code = " ".join(page.scripts + page.ld)
    code = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), code).replace("\\", "")
    if has(needle, code):
        return "script"
    return "code" if has(needle, html.unescape(body)) else "missing"


def audit_page(url, got, expect=()):
    r = {"url": url, "status": got.status, "final_url": got.url, "hops": len(got.hops), "redirects": got.hops}
    if got.error:
        r["error"] = got.error
    if got.status is None or got.loop:
        return r
    r["html"], r["content_type"] = got.is_html, got.kind
    if not got.is_html:
        return r
    body, p = got.text, Page()
    try:
        p.feed(body)
        p.close()
    except Exception as e:
        r["html_parse_error"] = str(e)
    title = re.sub(r"\s+", " ", p.title).strip()
    found = [c for c in p.canonicals if c]
    for link in got.headers.get_all("Link") or []:
        found += re.findall(r"<([^>]*)>\s*;[^,<]*\brel\s*=\s*\"?canonical\b", link, re.I)
    root = urljoin(got.url, p.base) if p.base else got.url
    full = list(dict.fromkeys(urljoin(root, c) for c in found))
    hidden = ["meta " + n for n, v in p.robots if hides(v)]
    hidden += ["X-Robots-Tag" for v in got.headers.get_all("X-Robots-Tag") or [] if hides(v)]
    r.update(title=title, title_len=len(title), meta_description=p.meta_desc, meta_len=len(p.meta_desc or ""),
             canonical=found[0] if found else None, canonicals=full,
             canonical_self=len(full) == 1 and same_page(full[0], got.url),
             noindex=bool(hidden), noindex_source=list(dict.fromkeys(hidden)), h1_count=p.h1,
             words=len("".join(p.words).split()), scripts=len(p.scripts),
             jsonld_blocks=len(p.ld), jsonld_errors=0)
    types, faq = set(), []
    for block in p.ld:
        try:
            data = json.loads(block)
            walk_types(data, types)
            walk_faq(data, faq)
        except (ValueError, RecursionError):
            r["jsonld_errors"] += 1
    r["jsonld_types"] = sorted(types)
    if "FAQPage" in types:
        seen = " %s " % plain(" ".join(p.words))
        joined = " %s " % plain("".join(p.words))        # a word can be cut by a tag
        r["faq_total"] = len(faq)
        r["faq_not_in_text"] = [q for q, a in faq if not all(
            " %s " % t in seen or " %s " % t in joined for t in (plain(q), a) if t)]
    r["flags"] = [text for name, text in (("FAQPage", "FAQPage (no Google rich result since 2026-05-07)"),
                                          ("HowTo", "HowTo (deprecated)")) if name in types]
    if got.cut:
        r["flags"].append("page is larger than %d MB, the rest was not read" % (PAGE_BYTES // 1_000_000))
    if expect:
        r["expect"] = {e: where(e, p, body) for e in expect}
    return r


# ---------- the whole site ----------

class Baseline:
    def __init__(self, site, preview=None):
        self.site, self.preview, self.cache, self.findings = site, preview, {}, []

    def get(self, url):
        if url not in self.cache:
            self.cache[url] = fetch(url)
        return self.cache[url]

    def add(self, severity, finding, url, evidence=""):
        item = {"severity": severity, "finding": finding, "url": url, "evidence": str(evidence)}
        if item not in self.findings:
            self.findings.append(item)

    def move(self, url):
        """On a preview, read the production address on the preview host instead."""
        if self.preview and bare(host_of(url)) == bare(self.preview):
            s, p = urlsplit(self.site), urlsplit(url)
            return urlunsplit((s.scheme, s.netloc, p.path, p.query, ""))
        return url

    def ours(self, url):
        return bare(host_of(url)) in {bare(h) for h in self.hosts}

    def run(self, sample=5, pages=(), expect=()):
        site, home = self.site, self.get(self.site + "/")
        if home.status is None:
            return None, home
        try:
            now = datetime.now(ZoneInfo("America/Chicago"))
        except Exception:                    # no time zone files on this machine
            now = datetime.now().astimezone()
        base = {"site": site, "measured_at": now.isoformat(timespec="seconds"), "preview_of": self.preview}
        self.hosts = {host_of(site), host_of(home.url)}
        base["home"] = {"status": home.status, "final_url": home.url, "hops": len(home.hops),
                        "https": home.url.startswith("https://"), "error": home.error}
        if home.status != 200 or home.error:
            self.add("Critical", "home page does not load", site + "/", home.error or "answers %s" % home.status)
        if not base["home"]["https"]:
            self.add("Critical", "home page is not on https", home.url)
        if bare(host_of(site)) != bare(host_of(home.url)):
            self.add("High", "home page redirects to another host", site + "/", home.url)
        groups = self.robots(base)
        urls = self.sitemap(base)
        self.small_files(base)
        listed = [self.move(u) for u in urls]
        listed = [u for u in listed if self.ours(u) and not same_page(u, site + "/") and not same_page(u, home.url)]
        asked = [self.move(urljoin(site + "/", p)) for p in pages]
        base["pages"] = []
        for url in dict.fromkeys([site + "/"] + asked + listed[:max(sample, 0)]):
            words = expect if url in asked or not asked else ()
            page = audit_page(url, self.get(url), words)
            page["robots_blocked"] = [b for b in BOTS if not allowed(groups, b, path_of(url))]
            base["pages"].append(page)
            self.judge(page, url in listed, base["robots"]["root_allowed"])
        self.findings.sort(key=lambda f: ORDER.index(f["severity"]))
        base["findings"] = self.findings
        return base, home

    def robots(self, base):
        url = self.site + "/robots.txt"
        got = self.get(url)
        fine = got.status == 200 and not got.error
        groups, lines = parse_robots(got.text) if fine and not got.is_html else ([], [])
        refused = got.status is not None and 400 <= got.status < 500 and got.status != 429
        root = {b: allowed(groups, b) for b in BOTS} if fine or refused else \
            "unknown: robots.txt %s" % (got.error or "answers %s" % got.status)
        base["robots"] = {"status": got.status, "sitemap_lines": lines, "root_allowed": root}
        if got.error or not (fine or refused):
            self.add("Critical", "robots.txt does not answer properly, Google may stop crawling", url,
                     got.error or "answers %s" % got.status)
        elif refused:
            self.add("Medium", "no robots.txt, so every bot is allowed and no Sitemap line exists", url,
                     "answers %s" % got.status)
        elif got.is_html:
            self.add("Medium", "robots.txt is a web page, so it holds no rules", url, got.kind)
        elif not lines:
            self.add("Medium", "no Sitemap line in robots.txt", url)
        if isinstance(root, dict):
            for bots, level, why in ((SEARCH, "Critical", "search"), (CITATION, "High", "AI search"),
                                     (ON_REQUEST, "Medium", "AI on a person's request"), (TRAINING, "Low", "AI training")):
                out = [b for b in bots if not root[b]]
                if out:
                    level = "Medium" if self.preview and level == "Critical" else level
                    self.add(level, "robots.txt blocks / for %s bots" % why, url, ", ".join(out))
        return groups

    def sitemap(self, base):
        lines = base["robots"]["sitemap_lines"]
        starts = [urljoin(self.site + "/", x) for x in lines] or [self.site + "/sitemap.xml"]
        urls, files, complete = read_sitemaps(starts, self.move)
        away = [u for u in urls if not self.ours(self.move(u))]
        base["sitemap"] = {"url_count": len(urls), "sources": starts, "complete": complete, "files": files,
                           "off_host": len(away)}
        for f in files:
            if f.get("error"):
                self.add("Critical", "sitemap cannot be used", f["url"], f["error"])
        if not urls and not any(f.get("error") for f in files):
            self.add("Critical", "sitemap lists no pages", starts[0])
        if away:
            self.add("High", "sitemap lists addresses on another host", starts[0],
                     "%d of %d, such as %s" % (len(away), len(urls), away[0]))
        return urls

    def small_files(self, base):
        llms = self.get(self.site + "/llms.txt")
        base["llms_txt_present"] = llms.status == 200 and not llms.error and not llms.is_html
        if not base["llms_txt_present"]:
            self.add("Low", "no llms.txt (no weight)", self.site + "/llms.txt")
        url = "%s/missing-page-test-%s" % (self.site, secrets.token_hex(6))
        got = self.get(url)
        base["missing_page"] = {"url": url, "status": got.status, "final_url": got.url, "hops": len(got.hops)}
        if got.status == 200 and not got.error:
            self.add("High", "a missing page answers 200 instead of 404", url,
                     "ends at %s" % got.url if got.hops else "answers 200")
        elif got.status is None or got.status >= 500:
            self.add("High", "a missing page gives an error instead of 404", url, got.error or got.status)

    def judge(self, p, listed, root):
        url, add = p["url"], self.add
        home = url == self.site + "/"
        if p["status"] != 200 or p.get("error"):
            if not home:
                add("Critical" if listed or p.get("error") == "redirect loop" or (p["status"] or 500) >= 500 else "High",
                    "sitemap lists a page that does not load" if listed else "page does not load", url,
                    p.get("error") or "answers %s" % p["status"])
            return
        if listed and p["hops"]:
            add("Critical", "sitemap lists an address that redirects", url, p["final_url"])
        if p["hops"] > 1:
            add("High", "redirect chain of %d hops" % p["hops"], url,
                " then ".join("%s to %s" % (s, u) for s, u in p["redirects"]))
        if isinstance(root, dict):
            for bots, level in ((SEARCH, "Critical"), (CITATION, "High"), (ON_REQUEST, "Medium")):
                out = [b for b in bots if b in p["robots_blocked"] and root[b]]
                if out:
                    add(level, "robots.txt blocks this page", url, ", ".join(out))
        if not p["html"]:
            for text in p.get("expect", {}):
                add("High", "expected text not checked, the page is not HTML", url, text)
            if home:
                add("High", "home page is not HTML", url, p["content_type"] or "no content type")
            return
        code = [s for s in p["noindex_source"] if s != "X-Robots-Tag"]
        if self.preview and code:
            add("Medium", "noindex in the page code of the preview: make sure production has none", url, ", ".join(code))
        elif p["noindex"] and not self.preview:
            add("Critical", "noindex hides the page from search", url, ", ".join(p["noindex_source"]))
        self.judge_canonical(p)
        if not p["title"]:
            add("High", "no title", url)
        elif p["title_len"] > 60:
            add("Medium", "title over 60 characters", url, p["title_len"])
        if p["jsonld_errors"]:
            add("High", "JSON-LD does not parse", url, "%d of %d blocks" % (p["jsonld_errors"], p["jsonld_blocks"]))
        if p["words"] < 30 and p["scripts"]:
            add("High", "almost no text in the HTML, a script may draw the page", url, "%d words" % p["words"])
        for text, place in p.get("expect", {}).items():
            if place != "text":
                add("High", "key content is not in the HTML as text", url, "%s: %s" % (
                    text, {"script": "only inside a script", "code": "only inside a tag"}.get(place, "missing")))
        if not p["meta_description"]:
            add("Medium", "no meta description", url)
        elif p["meta_len"] > 160:
            add("Medium", "meta description over 160 characters", url, p["meta_len"])
        if p["h1_count"] != 1:
            add("Medium", "%s H1" % ("no" if not p["h1_count"] else "more than one"), url, p["h1_count"])
        if p.get("faq_not_in_text"):
            add("Medium", "FAQ structured data is not in the page text", url, "%d of %d, first: %s" % (
                len(p["faq_not_in_text"]), p["faq_total"], p["faq_not_in_text"][0]))
        for flag in p["flags"]:
            add("Low", flag, url, "%d questions, %d not in the page text" % (
                p["faq_total"], len(p["faq_not_in_text"])) if flag.startswith("FAQPage") else "")

    def judge_canonical(self, p):
        url, full = p["url"], p["canonicals"]
        if not full:
            return self.add("High", "no canonical address", url)
        if len(full) > 1:
            self.add("High", "canonical addresses that disagree", url, ", ".join(full))
        for target in full:
            moved = self.move(target)
            if not self.ours(moved):
                self.add("Critical", "canonical points to another site", url, target)
            elif same_page(moved, p["final_url"]):
                p["canonical_self"] = len(full) == 1
            else:
                got = self.get(moved)
                if got.status != 200 or got.hops or got.error:
                    self.add("Critical", "canonical points to an address that does not answer 200", url, "%s: %s" % (
                        target, got.error or (got.hops[0][0] if got.hops else got.status)))
                else:
                    self.add("High", "canonical points to another page", url, target)


# ---------- output ----------

def cell(value):
    """One table cell: no line breaks, control characters or bars that would break the table."""
    text = re.sub(r"[\x00-\x1f\x7f-\x9f  ‪-‮⁦-⁩]+", " ", str(value))
    return text.replace("|", "\\|")


def show(base):
    home, robots, sm, miss = base["home"], base["robots"], base["sitemap"], base["missing_page"]
    print("# SEO baseline: %s (%s)" % (base["site"], base["measured_at"]))
    print(cell("home: %s -> %s hops=%s https=%s" % (home["status"], home["final_url"], home["hops"], home["https"])))
    print("robots: %s sitemap_lines=%d | sitemap urls=%s%d | missing page: %s | llms.txt=%s" % (
        robots["status"], len(robots["sitemap_lines"]), "" if sm["complete"] else "at least ", sm["url_count"],
        miss["status"], "yes" if base["llms_txt_present"] else "no"))
    if isinstance(robots["root_allowed"], dict):
        print("bots '/': " + ", ".join("%s=%s" % (b, "ok" if v else "BLOCKED") for b, v in robots["root_allowed"].items()))
    else:
        print("bots '/': " + cell(robots["root_allowed"]))
    print("\n| url | st | hops | title(len) | meta(len) | canon self | noindex | h1 | words | ld(err) | types |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in base["pages"]:
        row = [p["url"], p["status"], p["hops"]]
        if "title" in p:
            row += ["%s(%s)" % ("y" if p["title"] else "n", p["title_len"]),
                    "%s(%s)" % ("y" if p["meta_description"] else "n", p["meta_len"]), p["canonical_self"], p["noindex"],
                    p["h1_count"], p["words"], "%s(%s)" % (p["jsonld_blocks"], p["jsonld_errors"]),
                    ",".join(p["jsonld_types"])]
        else:
            row += [p.get("error") or "not HTML"] + ["-"] * 7
        print("| %s |" % " | ".join(cell(x) for x in row))
    for p in base["pages"]:
        for text, place in p.get("expect", {}).items():
            print(cell("expect %r on %s: %s" % (text, p["url"], place)))
    print("\n| severity | finding | url | evidence |\n|---|---|---|---|")
    for f in base["findings"]:
        print("| %s |" % " | ".join(cell(f[k]) for k in ("severity", "finding", "url", "evidence")))
    print("\nfindings: " + ", ".join("%s %d" % (o, sum(f["severity"] == o for f in base["findings"])) for o in ORDER))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Public-signal SEO baseline (GET requests only, no JavaScript).")
    ap.add_argument("site", help="https://site")
    ap.add_argument("--sample", type=int, default=5, help="how many sitemap pages to read besides the home page")
    ap.add_argument("--json", help="save everything to this file; missing folders are made")
    ap.add_argument("--page", action="append", default=[], help="also read this page of the site (repeatable)")
    ap.add_argument("--expect", action="append", default=[],
                    help="words that must be in the HTML of each --page, or of every page read when no --page is given")
    ap.add_argument("--preview", metavar="HOST", help="the site is a preview of this production host")
    args = ap.parse_args(argv)
    try:
        address = ascii_url(args.site if "://" in args.site else "https://" + args.site)
        site = urlunsplit(urlsplit(address)[:2] + ("", "", ""))
        preview = args.preview and host_of(ascii_url(
            args.preview if "://" in args.preview else "https://" + args.preview))
        pages = list(args.page)
        if path_of(address) != "/":
            pages.insert(0, path_of(address))
        job = Baseline(site, preview)
        for page in pages:
            target = job.move(ascii_url(urljoin(site + "/", page)))
            if bare(host_of(target)) != bare(host_of(site)):
                raise ValueError("--page %s is not on %s" % (page, site))
        if any(not e.strip() for e in args.expect):
            raise ValueError("--expect needs words")
    except (ValueError, UnicodeError) as e:
        ap.error(str(e))
    base, home = job.run(args.sample, pages, args.expect)
    if base is None:
        print("FAIL: home page unreachable, nothing was measured: %s: %s" % (home.url, home.error), file=sys.stderr)
        return 2
    show(base)
    if args.json:
        try:
            out = Path(args.json)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(base, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError as e:
            print("FAIL: could not write %s: %s" % (args.json, e), file=sys.stderr)
            return 1
        print("json: " + args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
