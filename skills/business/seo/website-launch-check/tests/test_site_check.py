"""Tests against a made-up site served on this machine only."""
import contextlib
import io
import json
import struct
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import site_check as s  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1200, 630) + b"\x08\x02\0\0\0"
WORDS = "Plain words that describe what this small made-up shop sells to people nearby. " * 4
GOOD = """<!doctype html><html lang="en"><head><title>Example Shop: garden tools and repair</title>
<meta name="description" content="Garden tools, sharpening and repair in a small made-up town. Open six days a week, with parts in stock and fair prices.">
<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="canonical" href="%(root)s%(path)s">
<meta property="og:title" content="x"><meta property="og:description" content="x"><meta property="og:image" content="%(root)s/share.png">
<meta name="twitter:card" content="summary"><link rel="icon" href="/share.png">
<script type="application/ld+json">{"@graph":[{"@type":"Store"},{"@type":["Place","Thing"]}]}</script></head>
<body><h1>Tools <img src="/share.png" alt="and repair"></h1><h2 id="prices">Prices</h2><p>%(words)s</p>
<a href="#prices">Prices</a><a href="/about">About</a><a href="mailto:a@example.com">Mail</a><svg><title>icon</title></svg>
<form action="/send" method="post"><label>Name <input name="n"></label><label for="m">Mail</label><input id="m" name="m">
<input type="hidden" name="h"></form></body></html>"""
BAD = """<html><head><meta name="robots" content="noindex, follow"><link rel="canonical" href="https://staging.example.org/">
<meta property="og:image" content="/none.png"><script type="application/ld+json">{"@type": "Store",}</script></head>
<body><h2>First</h2><h4>Jump</h4><img src="/a.png"><p>Lorem ipsum dolor. {{ name }}</p>
<a href="/gone">x</a><a href="/refuse">x</a><a href="#nowhere">x</a><a href="#">x</a>
<form action="/send"><input name="email"></form></body></html>"""


class Site(BaseHTTPRequestHandler):
    bad = False
    posts = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        Site.posts.append(self.path)

    def reply(self, code, body=b"", kind="text/html; charset=utf-8", **more):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for k, v in more.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body)

    def do_GET(self):
        root = f"http://127.0.0.1:{self.server.server_port}"
        p = self.path
        if p == "/old":
            return self.reply(301, Location="/hop")
        if p == "/hop":
            return self.reply(302, Location="/")
        if p == "/loop":
            return self.reply(302, Location="/loop")
        if p == "/refuse":
            return self.reply(403)
        if p == "/share.png":
            return self.reply(200, PNG, "image/png")
        if p == "/robots.txt":
            rule = "Disallow: /" if Site.bad else "Disallow: /private"
            return self.reply(200, f"User-agent: *\n{rule}\nSitemap: {root}/map.xml\n".encode(), "text/plain")
        if p == "/map.xml" and not Site.bad:
            return self.reply(200, f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{root}/</loc></url>'
                                   f"<url><loc>{root}/about</loc></url></urlset>".encode(), "application/xml")
        if p in ("/", "/about"):
            if Site.bad:
                return self.reply(200, BAD.encode())
            return self.reply(200, (GOOD % {"root": root, "path": p, "words": WORDS}).encode(),
                              X_Content_Type_Options="nosniff", X_Frame_Options="DENY")
        return self.reply(200 if Site.bad and p.startswith("/no-such") else 404)

    do_HEAD = do_GET


class SiteCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.root = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Site.bad, Site.posts = False, []

    def go(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["x", *argv]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = s.main()
            except SystemExit as e:
                code = e.code
        got = json.loads(out.getvalue()) if out.getvalue() else None
        return code, got, {c["check"]: c for c in got["checks"]} if got else {}

    def test_good_page_has_no_findings(self):
        code, got, _ = self.go(self.root + "/", "--problems")
        self.assertEqual((code, got["checks"]), (0, []))
        self.assertEqual(Site.posts, [])

    def test_bad_page(self):
        Site.bad = True
        code, _, c = self.go(self.root + "/")
        self.assertEqual(code, 1)
        for name in ("title", "open to search", "canonical address", "one main heading", "language set", "phone layout tag",
                     "image descriptions", "share image address", "share image loads", "structured data parses",
                     "missing page answers 404", "robots.txt lets search in", "links work"):
            self.assertEqual(c[name]["result"], "fail", name)
        for name in ("description", "heading order", "no leftover filler text", "links that go nowhere", "jump links",
                     "form 1 labels", "sitemap", "nosniff header", "text in the HTML"):
            self.assertEqual(c[name]["result"], "warn", name)
        self.assertEqual(c["links that refused the check"]["result"], "unknown")
        self.assertIn("/gone", c["links work"]["found"][0])
        self.assertEqual(c["jump links"]["found"], ["nowhere"])

    def test_preview_expects_noindex(self):
        Site.bad = True
        _, _, c = self.go(self.root + "/", "--preview", "--domain", "staging.example.org", "--links", "0")
        self.assertEqual(c["hidden from search (preview)"]["result"], "pass")
        self.assertEqual(c["canonical address"]["result"], "pass")
        self.assertNotIn("links work", c)

    def test_before_and_after(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "before.json")
            self.go(self.root + "/", "--save", f)
            Site.bad = True
            _, got, _ = self.go(self.root + "/", "--against", f)
            self.assertTrue(any(x.startswith("/ open to search") for x in got["compared"]["worse"]))
            self.assertIn("title", [x["what"] for x in got["compared"]["page facts changed"]])
            Site.bad = False
            _, got, _ = self.go(self.root + "/", "--against", f)
            self.assertEqual(got["compared"]["worse"] + got["compared"]["page facts changed"], [])

    def test_sitemap_pages_and_repeated_title(self):
        _, got, c = self.go(self.root + "/", "--from-sitemap", "5")
        self.assertEqual(len(got["pages"]), 2)
        self.assertIn("same title on several pages", c)

    def test_redirects(self):
        _, _, c = self.go(self.root + "/old")
        self.assertEqual(len(c["redirects"]["found"]), 2)
        self.assertEqual(self.go(self.root + "/loop")[0], 4)

    def test_page_that_does_not_load(self):
        self.assertEqual(self.go(self.root + "/gone")[0], 4)
        self.assertEqual(self.go("http://127.0.0.1:9/")[0], 4)

    def test_wrong_input(self):
        for argv in (["example.com"], ["file:///etc/passwd"], [self.root, "https://example.com"],
                     [self.root, "--against", "/nope.json"]):
            self.assertEqual(self.go(*argv)[0], 2, argv)

    def test_jpeg_size(self):
        jpg = b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x11\x08" + struct.pack(">HH", 630, 1200) + b"\x03" * 10
        self.assertEqual(s.image_size(jpg), (1200, 630))



class Parts(unittest.TestCase):
    def blocked(self, text, path="/launch"):
        return s.robots_block(s.robots_rules(text), "https://example.com" + path)

    def test_robots(self):
        self.assertEqual(self.blocked("\ufeffUser-agent: *\nDisallow: /"), ["*"])
        self.assertEqual(self.blocked("User-agent: Googlebot\nDisallow: /"), ["googlebot"])
        self.assertEqual(self.blocked("User-agent: *\nDisallow: /launch"), ["*"])
        self.assertEqual(self.blocked("User-agent: *\nDisallow: /laun*h$", "/launch?a=1"), [])
        self.assertEqual(self.blocked("User-agent: *\nDisallow: /\nAllow: /launch"), [])
        self.assertEqual(self.blocked("User-agent: *\nDisallow:\n\nUser-agent: BadBot\nDisallow: /"), [])
        self.assertEqual(self.blocked("User-agent: A\nUser-agent: *\nDisallow: /  # all"), ["*"])

    def test_test_addresses(self):
        site = "https://www.example.com/"
        for url in ("http://localhost:3000/", "http://nas.local/", "https://staging.example.com/", "https://shop-dev.example.com"):
            self.assertEqual(s.test_address(url, site), "sure", url)
        for url in ("https://dev.to/x", "https://localhostingco.com/", "https://preview.ninja/", "https://developer.example.com/"):
            self.assertIsNone(s.test_address(url, site), url)
        self.assertEqual(s.test_address("https://dev.mysql.com/doc", site), "maybe")

    def test_odd_input_does_not_crash(self):
        self.assertEqual(s.join("https://example.com/", "http://[::1"), "")
        deep = '<script type="application/ld+json">' + "[" * 100000 + "</script>"
        page = f'<html><body><a href="http://[::1">x</a><a href="https://a.example:port/">y</a>{deep}<p>end</p></body></html>'
        got = {"status": 200, "url": "https://example.com/", "headers": {"content-type": "text/html"},
               "body": page.encode(), "hops": [], "error": None}
        rep = s.Report()
        opts = mock.Mock(preview=False, domain=None)
        with mock.patch.object(s, "fetch", return_value=got):
            s.check_page(rep, "https://example.com/", opts)
        rows = {r["check"]: r["result"] for r in rep.rows}
        self.assertEqual((rows["structured data parses"], rows["links that cannot be read"]), ("fail", "fail"))

    def test_many_open_paragraphs_are_fast(self):
        start = s.time.monotonic()
        s.Page("https://example.com/").feed("<p>word" * 200000)
        self.assertLess(s.time.monotonic() - start, 10)

    def test_slow_body_stops(self):
        class Slow:
            def read1(self, n):
                s.time.sleep(0.02)
                return b"x"
        with self.assertRaises(TimeoutError):
            s.body_of(Slow(), 0.1)

    def test_charset(self):
        self.assertEqual(s.decode('<meta charset="windows-1252">caf\xe9'.encode("cp1252"), "text/html")[-4:], "caf\xe9")

    def test_packed_sitemap_parts(self):
        import gzip
        page = b"<urlset><url><loc>https://example.com/a</loc></url></urlset>"
        self.assertEqual(s.sitemap(s.body_of(io.BytesIO(gzip.compress(page)), 5)), (False, ["https://example.com/a"]))
        self.assertEqual(s.sitemap(b"<sitemapindex><sitemap><loc>https://example.com/s.xml.gz</loc></sitemap></sitemapindex>")[0], True)

    def test_site_that_went_down_is_not_better(self):
        row = lambda check, result: {"where": "https://example.com/", "check": check, "result": result}  # noqa: E731
        old = {"pages": [], "checks": [row("page loads", "pass"), row("title length", "warn"), row("title", "pass")]}
        got = s.compare(old, {"pages": [], "checks": [row("page loads", "fail")]})
        self.assertEqual((got["better"], len(got["not checked now"]), len(got["worse"])), ([], 2, 1))

    def test_a_crash_is_not_a_failed_site(self):
        err = io.StringIO()
        with mock.patch.object(s, "main", side_effect=RuntimeError("x")), contextlib.redirect_stderr(err):
            self.assertEqual(s.run(), 3)
        self.assertIn("nothing about the site", err.getvalue())


if __name__ == "__main__":
    unittest.main()
