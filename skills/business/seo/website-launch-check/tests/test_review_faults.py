"""One test per fault found in review. The web is a made-up dictionary: nothing goes over the network."""
import contextlib
import io
import json
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import site_check as s  # noqa: E402

HOME = "https://example.com/"


def page(body="", head="", path="", title="A made-up shop for garden tools"):
    return f'''<html lang="en"><head><title>{title}</title>{head}<link rel="canonical" href="{HOME}{path}">
<meta name="viewport" content="width=device-width"></head><body><h1>Tools</h1>{body}</body></html>'''


class Faults(unittest.TestCase):
    def go(self, web, *argv, start=HOME):
        """web: address -> html, or (status, body, content type, final address, more headers)."""
        def fetch(url, method="GET", timeout=20):
            got = web.get(url, (404, "", "text/html"))
            if isinstance(got, str):
                got = (200, got, "text/html")
            status, body, kind, final, more = (*got, None, {})[:5] if len(got) < 5 else got
            return {"status": status, "url": final or url, "headers": {"content-type": kind, **(more or {})},
                    "body": body.encode(), "hops": [[301, url]] if final else [], "error": None if status else body}
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(s, "fetch", fetch), mock.patch.object(sys, "argv", ["x", start, *argv]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = s.main()
            except SystemExit as e:
                code = e.code
        got = json.loads(out.getvalue()) if out.getvalue() else {"checks": []}
        self.err = err.getvalue()
        return code, {c["check"]: c for c in got["checks"]}, got

    def result(self, check, web, *argv, **kw):
        return self.go(web, *argv, **kw)[1].get(check, {}).get("result")

    def test_every_hidden_rule_counts(self):
        for head in ('<meta name="robots" content="max-snippet:-1"><meta name="robots" content="noindex">',
                     '<meta name="googlebot" content="none">', '<meta name="ROBOTS" content="NOINDEX,follow">',
                     '<meta name="robots" content="noindex nofollow">'):
            self.assertEqual(self.result("open to search", {HOME: page(head=head)}), "fail", head)
        for header, want in (("all\nnoindex", "fail"), ("googlebot: noindex", "fail"), ("otherbot: noindex, nofollow", "pass"),
                             ("otherbot: noindex\nnone", "fail"), ("max-image-preview:none", "pass"),
                             ("unavailable_after: Friday, 25 Jun 2100 15:00:00 PST, noindex", "fail")):
            web = {HOME: (200, page(), "text/html", None, {"x-robots-tag": header})}
            self.assertEqual(self.result("open to search", web), want, header)
        self.assertEqual(self.result("open to search", {HOME: page(head='<meta name="robots" content="max-image-preview:none">')}), "pass")

    def test_repeated_header_is_kept(self):
        from email.message import Message
        m = Message()
        m["X-Robots-Tag"] = "all"
        m["X-Robots-Tag"] = "noindex"
        self.assertEqual(s.all_headers(m), {"x-robots-tag": "all\nnoindex"})

    def test_sent_to_another_site(self):
        check = "stays on the same site"
        for final, want in (("https://other.com/", "fail"), ("https://staging.example.com/", "fail"),
                            ("https://en.example.com/", "warn"),
                            ("https://www.example.com/", None)):
            self.assertEqual(self.result(check, {HOME: (200, page(), "text/html", final)}), want, final)
        web = {"https://p.test-host.dev/": (200, page(), "text/html", HOME)}
        self.assertEqual(self.result(check, web, "--preview", "--domain", "example.com", start="https://p.test-host.dev/"), "fail")

    def test_files_and_forms_on_test_sites(self):
        for bit in ('<form action="https://staging.example.com/send"></form>', '<script src="http://localhost:3000/a.js"></script>',
                    '<img alt="" src="https://dev.example.com/a.png">', '<a href="https://staging2.example.com/">x</a>',
                    '<a href="https://test.example.com/">x</a>', '<img alt="" src="/a.png" srcset="/a.png 1x, https://stage.example.com/b.png 2x">'):
            self.assertEqual(self.result("nothing on test sites", {HOME: page(bit)}), "fail", bit)
        share = '<meta property="og:image" content="https://staging.example.com/a.png">'
        self.assertEqual(self.result("nothing on test sites", {HOME: page(head=share)}), "fail")
        self.assertEqual(self.result("nothing on test sites", {HOME: page('<a href="/a">x</a>')}), "pass")

    def test_preview_that_uses_another_test_site(self):
        root, check = "https://my-shop.vercel.app/", "nothing on test sites"
        for bit, want in (('<a href="https://staging.example.com/">x</a>', "fail"), ('<a href="https://my-shop.vercel.app/a">x</a>', "pass"),
                          ('<form action="https://staging.example.com/send"></form>', "fail")):
            self.assertEqual(self.result(check, {root: page(bit)}, "--preview", "--domain", "example.com", start=root), want, bit)

    def test_real_names_with_test_in_them(self):
        web = {HOME: page('<a href="https://speed-test.example.com/">x</a><a href="https://contest.example.com/">x</a>')}
        checks = self.go(web)[1]
        self.assertEqual(checks["nothing on test sites"]["result"], "pass")
        self.assertEqual(checks["addresses that look like test sites"]["found"], ["https://speed-test.example.com/"])

    def test_country_domains(self):
        self.assertEqual(s.test_address("https://dev.other.co.uk/", "https://example.co.uk/"), "maybe")
        self.assertEqual(s.test_address("https://dev.example.co.uk/", "https://example.co.uk/"), "sure")
        self.assertIsNone(s.test_address("https://test.co.uk/", "https://example.co.uk/"))
        self.assertEqual(s.test_address("https://my-shop.vercel.app/", HOME), "maybe")

    def test_other_sites_that_refuse_scripts(self):
        body = '<a href="https://a.com/">a</a><a href="https://b.com/">b</a>'
        web = {HOME: page(body), "https://a.com/": (999, "", ""), "https://b.com/": (503, "", "")}
        checks = self.go(web)[1]
        self.assertEqual(checks["links work"]["result"], "pass")
        self.assertEqual(len(checks["links that refused the check"]["found"]), 2)
        web = {HOME: page('<a href="/x">x</a>'), HOME + "x": (503, "", "")}
        self.assertEqual(self.result("links work", web), "fail")

    def test_dead_website_is_a_broken_link(self):
        web = {HOME: page('<a href="https://gone.example/">x</a>'), "https://gone.example/": (None, "no such website", "")}
        self.assertEqual(self.result("links work", web), "fail")
        for number, want in ((socket.EAI_NONAME, "no such website"), (socket.EAI_AGAIN, "later")):
            error = s.urllib.error.URLError(socket.gaierror(number, "later"))
            with mock.patch.object(s.OPENER, "open", side_effect=error):
                self.assertIn(want, s.fetch(HOME)["error"])

    def test_domain_may_be_typed_as_an_address(self):
        for name in ("https://example.com", "example.com", "https://www.Example.com/shop", "www.example.com"):
            self.assertEqual(self.result("canonical address", {HOME: page()}, "--domain", name), "pass", name)
        for bad in ("oops", "http://["):
            self.assertEqual(self.go({HOME: page()}, "--domain", bad)[0], 2)

    def test_preview_reads_its_own_copy_of_the_sitemap_pages(self):
        root = "https://p.test-host.dev/"
        xml = f"<urlset><url><loc>{HOME}</loc></url><url><loc>{HOME}about</loc></url></urlset>"
        web = {root: page(), root + "about": page(path="about"), root + "sitemap.xml": (200, xml, "application/xml")}
        got = self.go(web, "--preview", "--domain", "example.com", "--from-sitemap", "5", start=root)[2]
        self.assertEqual([p["url"] for p in got["pages"]], [root, root + "about"])
        web[root + "robots.txt"] = (200, f"User-agent: *\nSitemap: {HOME}sitemap.xml", "text/plain")
        web[HOME + "sitemap.xml"] = (200, f"<urlset><url><loc>{HOME}old</loc></url></urlset>", "application/xml")
        got = self.go(web, "--preview", "--domain", "example.com", "--from-sitemap", "5", start=root)[2]
        self.assertEqual([p["url"] for p in got["pages"]], [root, root + "about"])
        checks = self.go(web, "--preview", "--from-sitemap", "5", start=root)[1]
        self.assertEqual(checks["pages from the sitemap"]["result"], "warn")

    def test_pages_that_differ_only_after_the_question_mark(self):
        one, two = HOME + "p?id=1", HOME + "p?id=2"
        web = {one: page(title="First made-up product of the shop"), two: page(title="Second made-up product of the shop")}
        with tempfile.TemporaryDirectory() as d:
            self.go(web, two, "--save", d + "/b.json", start=one)
            got = self.go(web, two, "--against", d + "/b.json", start=one)[2]
        self.assertEqual(got["compared"]["page facts changed"], [])

    def test_robots_file_with_the_wrong_label(self):
        check = "robots.txt lets search in"
        web = {HOME: page(), HOME + "robots.txt": (200, "User-agent: *\nDisallow: /", "text/html")}
        self.assertEqual(self.result(check, web), "fail")
        web[HOME + "robots.txt"] = (200, "\n<!doctype html><p>Disallow: /", "text/html")
        self.assertEqual(self.result(check, web), "pass")

    def test_plain_http_files_of_every_kind(self):
        for bit in ('<img alt="" src="/a.png" srcset="http://x.com/a.png 2x">', '<img alt="" src="/a.png" srcset="/a.png 1x,http://x.com/a.png 2x">', '<video src="http://x.com/a.mp4"></video>',
                    '<video poster="http://x.com/a.png"></video>', '<video><source src="HTTP://x.com/a.mp4"></video>'):
            self.assertEqual(self.result("everything over https", {HOME: page(bit)}), "fail", bit)

    def test_spanish_is_not_filler(self):
        self.assertEqual(self.result("no leftover filler text", {HOME: page("<p>Todo para tu jardín</p>")}), "pass")
        self.assertEqual(self.result("no leftover filler text", {HOME: page("<p>TODO write this</p>")}), "warn")

    def test_save_to_a_missing_folder_stops_first(self):
        self.assertEqual(self.go({}, "--save", "/no/such/folder/a.json")[0], 2)
        self.assertIn("does not exist", self.err)

    def test_slow_headers_stop(self):
        server = socket.create_server(("127.0.0.1", 0))

        def drip():
            c = server.accept()[0]
            with contextlib.suppress(OSError):
                c.sendall(b"HTTP/1.1 200 OK\r\n")
                for _ in range(60):
                    c.sendall(b"X")
                    s.time.sleep(0.1)
        threading.Thread(target=drip, daemon=True).start()
        start = s.time.monotonic()
        got = s.fetch(f"http://127.0.0.1:{server.getsockname()[1]}/", timeout=0.5)
        self.assertIsNone(got["status"])
        self.assertLess(s.time.monotonic() - start, 3)


if __name__ == "__main__":
    unittest.main()
