#!/usr/bin/env python3
"""Read-only smoke check of a live site (stdlib only; GET requests only).

Checks per URL: status 200, final URL (redirect hops), title present, one H1,
meta robots has no noindex, canonical is self, no mixed http:// asset links.
Checks per site: robots.txt and sitemap.xml respond, sitemap URLs all return
200 (capped at --max-urls). Forms are NOT submitted: each form is reported
with its action and method and marked "not exercised".
"""
import re, ssl, sys, urllib.parse, urllib.request
from xml.etree import ElementTree

UA = "e7-smoke-check/0.1 (+read-only site check)"
ctx = ssl.create_default_context()


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        body = r.read(2_000_000).decode("utf-8", "replace")
        return r.status, r.geturl(), body


def page(url):
    f = []
    try:
        status, final, html = get(url)
    except Exception as e:  # network error is a finding, not a crash
        return [{"check": "status", "result": "FAIL", "detail": type(e).__name__}]
    f.append({"check": "status", "result": "PASS" if status == 200 else "FAIL", "detail": status})
    f.append({"check": "redirects", "result": "PASS" if final.rstrip("/") == url.rstrip("/") else "WARN",
              "detail": final if final.rstrip("/") != url.rstrip("/") else "none"})
    t = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    f.append({"check": "title", "result": "PASS" if t and t.group(1).strip() else "FAIL", "detail": re.sub(r"\s+", " ", t.group(1)).strip()[:80] if t else "missing"})
    h1 = len(re.findall(r"<h1[\s>]", html, re.I))
    f.append({"check": "single_h1", "result": "PASS" if h1 == 1 else "WARN", "detail": h1})
    robots = re.search(r'<meta[^>]+name="robots"[^>]*content="([^"]*)"', html, re.I) or \
        re.search(r'<meta[^>]+content="([^"]*)"[^>]+name="robots"', html, re.I)
    if robots:
        f.append({"check": "robots_meta", "result": "FAIL" if "noindex" in robots.group(1) else "PASS",
                  "detail": robots.group(1)})
    can = re.search(r'<link[^>]+rel="canonical"[^>]*href="([^"]*)"', html, re.I) or \
        re.search(r'<link[^>]+href="([^"]*)"[^>]+rel="canonical"', html, re.I)
    if can:
        same = urllib.parse.urlsplit(can.group(1)).netloc == urllib.parse.urlsplit(url).netloc
        f.append({"check": "canonical_self", "result": "PASS" if same else "FAIL", "detail": can.group(1)})
    insecure = re.search(r'(?:src|href)="http://', html)
    f.append({"check": "insecure_assets", "result": "FAIL" if insecure else "PASS",
              "detail": "http:// link found" if insecure else "none"})
    forms = list(re.finditer(r"<form\b([^>]*)>", html, re.I))
    if not forms:
        f.append({"check": "form", "result": "INFO", "detail": "no form in the HTML of this page"})
    for m in forms:
        a = re.search(r'action="([^"]*)"', m.group(1))
        f.append({"check": "form", "result": "NOT_EXERCISED",
                  "detail": (a.group(1) if a else "(no action attribute)")[:80]})
    return f


def site(base, paths, max_urls):
    out = {base: []}
    o = out[base]
    try:
        s, _, rb = get(base + "/robots.txt")
        o.append({"check": "robots_txt", "result": "PASS" if s == 200 else "FAIL", "detail": s})
        o.append({"check": "robots_has_sitemap", "result": "PASS" if "sitemap" in rb.lower() else "WARN", "detail": ""})
    except Exception as e:
        o.append({"check": "robots_txt", "result": "FAIL", "detail": type(e).__name__})
    sm = []
    try:
        s, _, sb = get(base + "/sitemap.xml")
        o.append({"check": "sitemap_xml", "result": "PASS" if s == 200 else "FAIL", "detail": s})
        for loc in ElementTree.fromstring(sb).iter():
            if loc.tag.endswith("loc") and (loc.text or "").startswith(base):
                sm.append(loc.text.strip())
    except Exception as e:
        o.append({"check": "sitemap_xml", "result": "FAIL", "detail": type(e).__name__})
    o.append({"check": "sitemap_url_count", "result": "INFO", "detail": len(sm)})
    bad = []
    for u in sm[:max_urls]:
        try:
            s, _, _ = get(u)
            if s != 200:
                bad.append((u, s))
        except Exception as e:
            bad.append((u, type(e).__name__))
    o.append({"check": "sitemap_urls_200", "result": "PASS" if not bad else "FAIL",
              "detail": f"checked {min(len(sm), max_urls)}", "bad": bad[:10]})
    for p in paths:
        for item in page(p if p.startswith("http") else base + p):
            item["url"] = p
            o.append(item)
    return out


if __name__ == "__main__":
    base = sys.argv[1]
    paths = sys.argv[2].split(",") if len(sys.argv) > 2 else ["/"]
    mx = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    import json
    res = site(base, paths, mx)
    flat = [i for v in res.values() for i in v]
    print(json.dumps({"site": base, "fail": sum(i["result"] == "FAIL" for i in flat),
                      "warn": sum(i["result"] == "WARN" for i in flat),
                      "not_exercised": sum(i["result"] == "NOT_EXERCISED" for i in flat),
                      "checks": flat}, indent=1))
    sys.exit(1 if any(i["result"] == "FAIL" for i in flat) else 0)
