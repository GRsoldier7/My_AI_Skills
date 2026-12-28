"""Tests against a made-up site with planted faults, served on this machine only."""
import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "scripts")]
import fake_site  # noqa: E402
import seo_baseline as s  # noqa: E402

OLD_KEYS = {"url", "status", "final_url", "hops", "title", "title_len", "meta_description", "meta_len", "canonical",
            "canonical_self", "noindex", "h1_count", "jsonld_blocks", "jsonld_errors", "jsonld_types", "flags"}


class Base(unittest.TestCase):
    def site(self, **options):
        site = fake_site.Site(**options)
        threading.Thread(target=site.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        return site

    def command(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = s.main([str(a) for a in argv])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def go(self, site, *argv, address=None):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "runs" / "new" / "out.json"        # folders that do not exist yet
            code, text, err = self.command(address or site.root, "--json", out, *argv)
            self.assertEqual(code, 0, err)
            self.text = text
            return json.loads(out.read_text(encoding="utf-8"))

    def pages(self, *paths, **options):
        site = self.site(**options)
        data = self.go(site, "--sample", 0, *[x for p in paths for x in ("--page", p)])
        self.found = {(f["url"][len(site.root):], f["severity"], f["finding"]) for f in data["findings"]}
        return {p["url"][len(site.root):]: p for p in data["pages"]}


class PlantedFaults(Base):
    def test_faq_data_is_compared_with_the_page_text(self):
        got = self.pages("/faq-good", "/faq-bad")
        self.assertEqual((got["/faq-good"]["faq_total"], got["/faq-good"]["faq_not_in_text"]), (2, []))
        self.assertEqual(got["/faq-bad"]["faq_not_in_text"], ["What's the price?"])
        words = "FAQ structured data is not in the page text"
        self.assertIn(("/faq-bad", "Medium", words), self.found)
        self.assertNotIn(("/faq-good", "Medium", words), self.found)
        self.assertNotIn("faq_total", self.pages("/good")["/good"])

    def test_whole_run_finds_every_planted_fault(self):
        site = self.site()
        data = self.go(site, "--sample", 10)
        found = {(f["severity"], f["url"][len(site.root):]): f for f in data["findings"]}
        for key, words in {("Critical", "/hidden"): "noindex", ("Critical", "/off-site"): "another site",
                           ("High", "/old"): "chain of 2", ("Critical", "/gone"): "does not load",
                           ("High", "/robots.txt"): "AI search"}.items():
            self.assertIn(words, found[key]["finding"])
        self.assertTrue(any("missing page answers 200" in f["finding"] for f in data["findings"]))
        self.assertEqual(data["sitemap"]["url_count"], 7)
        self.assertEqual([f["severity"] for f in data["findings"]],
                         sorted((f["severity"] for f in data["findings"]), key=s.ORDER.index))
        self.assertEqual(site.methods, {"GET"})

    def test_old_fields_are_still_there(self):
        data = self.go(self.site(), "--sample", 1)
        self.assertLessEqual({"site", "measured_at", "home", "robots", "sitemap", "llms_txt_present", "pages"}, set(data))
        self.assertLessEqual({"status", "final_url", "hops", "https"}, set(data["home"]))
        self.assertLessEqual({"status", "sitemap_lines", "root_allowed"}, set(data["robots"]))
        self.assertLessEqual(OLD_KEYS, set(data["pages"][0]))
        self.assertRegex(data["measured_at"], r"-0[56]:00$")    # US Central time, winter or summer

    def test_good_page_is_clean(self):
        got = self.pages("/good")["/good"]
        self.assertTrue(got["canonical_self"])
        self.assertFalse([f for f in self.found if f[0] == "/good"])

    def test_noindex_wherever_it_hides(self):
        got = self.pages("/hidden", "/hidden-google", "/hidden-header", "/good")
        self.assertEqual({k: v["noindex_source"] for k, v in got.items() if k != "/"}, {
            "/hidden": ["meta robots"], "/hidden-google": ["meta googlebot"], "/hidden-header": ["X-Robots-Tag"], "/good": []})

    def test_canonicals(self):
        got = self.pages("/dead-canonical", "/two-canonicals", "/relative", "/off-site")
        self.assertTrue(got["/relative"]["canonical_self"])
        self.assertFalse(got["/two-canonicals"]["canonical_self"])
        self.assertIn(("/dead-canonical", "Critical", "canonical points to an address that does not answer 200"), self.found)
        self.assertIn(("/two-canonicals", "High", "canonical addresses that disagree"), self.found)
        self.assertIn(("/off-site", "Critical", "canonical points to another site"), self.found)

    def test_broken_json_ld(self):
        got = self.pages("/broken-ld")
        self.assertEqual((got["/broken-ld"]["jsonld_blocks"], got["/broken-ld"]["jsonld_errors"]), (2, 1))
        self.assertIn(("/broken-ld", "High", "JSON-LD does not parse"), self.found)
        self.assertEqual(got["/"]["jsonld_types"], ["Store"])   # type with "; charset=utf-8"

    def test_redirects(self):
        got = self.pages("/old", "/one-hop", "/loop-a", "/to-file", "/accent")
        self.assertEqual([got[p]["hops"] for p in ("/old", "/one-hop")], [2, 1])
        self.assertEqual(got["/loop-a"]["error"], "redirect loop")
        self.assertIn(("/loop-a", "Critical", "page does not load"), self.found)
        self.assertIn("do not open", got["/to-file"]["error"])
        self.assertTrue(got["/accent"]["final_url"].endswith("/caf%C3%A9"))
        self.assertEqual(got["/accent"]["status"], 200)
        self.assertFalse([f for f in self.found if f[0] == "/one-hop"])

    def test_page_blocked_by_robots(self):
        got = self.pages("/private/page")["/private/page"]
        self.assertIn("Googlebot", got["robots_blocked"])
        self.assertIn(("/private/page", "Critical", "robots.txt blocks this page"), self.found)

    def test_text_details(self):
        got = self.pages("/bar", "/latin", "/a&b", "/empty-shell")
        self.assertEqual(got["/"]["title"], "Made-up garden tools")     # not the title of the svg icon
        self.assertEqual(got["/latin"]["title"], "Caf\u00e9")
        self.assertEqual(got["/a&b"]["status"], 200)
        self.assertIn(("/empty-shell", "High", "almost no text in the HTML, a script may draw the page"), self.found)
        self.assertEqual(s.cell("a | b\n\x1b[31mc"), "a \\| b [31mc")


class Expect(Base):
    def test_price_only_in_script(self):
        site = self.site()
        pages = ["/price-in-script", "/price-in-text", "/price-149", "/good"]
        data = self.go(site, "--sample", 0, "--expect", "$49", *[x for p in pages for x in ("--page", p)])
        got = {p["url"][len(site.root):]: p.get("expect", {}).get("$49") for p in data["pages"]}
        self.assertEqual(got, {"/": None, "/price-in-script": "script", "/price-in-text": "text",
                               "/price-149": "missing", "/good": "missing"})
        self.assertEqual(sum(f["finding"] == "key content is not in the HTML as text" for f in data["findings"]), 3)

    def test_without_page_the_home_page_is_checked(self):
        data = self.go(self.site(), "--sample", 0, "--expect", "SHARPENING and repair")
        self.assertEqual(data["pages"][0]["expect"], {"SHARPENING and repair": "text"})


class SiteFiles(Base):
    def test_blocked_bots(self):
        data = self.go(self.site(), "--sample", 0)
        self.assertEqual({b for b, ok in data["robots"]["root_allowed"].items() if not ok}, {"GPTBot", "PerplexityBot"})
        self.assertFalse(data["llms_txt_present"])              # a web page is not an llms.txt
        self.assertIn("PerplexityBot=BLOCKED", self.text)

    def test_robots_status(self):
        for answer, kind in (((404, "no", "text/plain"), dict), ((503, "no", "text/plain"), str), ((429, "no", "text/plain"), str),
                             ((200, "<!doctype html><html>User-agent: *\nDisallow: /", "text/html"), dict)):
            data = self.go(self.site(robots=answer), "--sample", 0)
            self.assertIsInstance(data["robots"]["root_allowed"], kind, answer)
            if kind is dict:
                self.assertTrue(all(data["robots"]["root_allowed"].values()), answer)
            worst = {f["severity"] for f in data["findings"] if f["url"].endswith("/robots.txt")}
            self.assertEqual(worst, {"Critical"} if kind is str else {"Medium"}, answer)

    def test_sitemap_that_is_no_sitemap(self):
        for answer in ((404, "x", "text/html"), (200, "<!doctype html><html></html>", "text/html"), (200, "<urlset></urlset>", "text/xml")):
            data = self.go(self.site(sitemap=answer), "--sample", 3)
            self.assertEqual(data["sitemap"]["url_count"], 0)
            self.assertTrue(any(f["severity"] == "Critical" and "sitemap" in f["finding"] for f in data["findings"]), answer)

    def test_real_404_is_clean(self):
        data = self.go(self.site(soft_404=False), "--sample", 0)
        self.assertEqual(data["missing_page"]["status"], 404)
        self.assertFalse([f for f in data["findings"] if "missing page" in f["finding"]])

    def test_other_hosts_are_counted_and_never_opened(self):
        data = self.go(self.site(sitemap=(200, "<urlset><url><loc>https://shop.invalid/a</loc></url></urlset>", "text/xml")))
        self.assertEqual((data["sitemap"]["off_host"], len(data["pages"])), (1, 1))

    def test_preview_reads_the_preview_not_production(self):
        xml = "<urlset><url><loc>https://www.shop.invalid/good</loc></url></urlset>"
        site = self.site(sitemap=(200, xml, "text/xml"), home_header="noindex",
                         robots=(200, "User-agent: *\nDisallow:\nSitemap: https://shop.invalid/sitemap.xml", "text/plain"))
        data = self.go(site, "--preview", "shop.invalid")
        self.assertEqual([p["url"] for p in data["pages"]], [site.root + "/", site.root + "/good"])
        self.assertTrue(data["pages"][0]["noindex"])
        self.assertFalse([f for f in data["findings"] if "noindex" in f["finding"] or "another host" in f["finding"]])


class Rules(unittest.TestCase):
    def test_robots_rules(self):
        for text, path, want in (
                ("User-agent: *\nDisallow: /a\nAllow: /a/b", "/a/b/c", True), ("User-agent: *\nDisallow: /a\nAllow: /a", "/a", True),
                ("User-agent: *\nDisallow: /*.pdf$", "/x.pdf", False), ("User-agent: *\nDisallow: /*.pdf$", "/x.pdf?a", True),
                ("User-agent: *\nDisallow: /$", "/", False), ("User-agent: *\nDisallow: /$", "/a", True),
                ("User-agent: *\nDisallow: *", "/", False), ("User-agent: *\nDisallow:", "/", True),
                ("User-agent: *\nDisallow: /\n\nUser-agent: Googlebot\nDisallow: /x", "/", True),
                ("User-agent: googlebot/2.1\nDisallow: /a\n\nUser-agent: Googlebot\nDisallow: /b", "/a", False),
                ("User-agent: *\nDisallow: /caf\u00e9", "/caf%c3%a9", False), ("User-agent: *\nDisallow: / # all", "/", False),
                ("User-agent: *\nDisallow: /a*a*a$", "/aa", True)):
            self.assertEqual(s.allowed(s.parse_robots(text)[0], "Googlebot", path), want, (text, path))

    def test_hides(self):
        for value, want in (("noindex", True), ("NONE", True), ("noindex nofollow", True), ("index, follow", False),
                            ("max-image-preview: none", False), ("bingbot: noindex", False), ("googlebot: nofollow, noindex", True),
                            ("unavailable_after: Friday, 25 Jun 2100 15:00:00 GMT, noindex", True)):
            self.assertEqual(s.hides(value), want, value)

    def test_same_page(self):
        self.assertTrue(s.same_page("https://Example.com:443/a/", "https://example.com/a#top"))
        self.assertFalse(s.same_page("http://example.com/a", "https://example.com/a"))
        self.assertFalse(s.same_page("https://example.com/A", "https://example.com/a"))


class Trouble(Base):
    def test_nothing_measured_is_exit_2(self):
        site = fake_site.Site()
        site.server_close()                                     # nobody listens on this port now
        code, out, err = self.command(site.root)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("refused", err)

    def test_wrong_input_is_exit_2(self):
        for argv in (["ftp://example.com"], ["https://"], ["https://me:" + "sec" + "ret" + "@example.com"], ["https://exa mple.com:x"],
                     ["https://example.com", "--page", "https://other.example/"], ["https://example.com", "--expect", " "]):
            with mock.patch.object(s, "fetch", side_effect=AssertionError("nothing may be fetched")):
                self.assertEqual(self.command(*argv)[0], 2, argv)

    def test_path_in_the_address_becomes_a_page(self):
        site = self.site()
        data = self.go(site, "--sample", 0, address=site.root + "/good")
        self.assertEqual((data["site"], len(data["pages"])), (site.root, 2))
        self.assertIn("/robots.txt", site.paths)

    def test_cut_off_and_dripping_answers(self):
        self.assertIn("cut off", self.pages("/cut")["/cut"]["error"])
        with mock.patch.object(s, "TOTAL_SECONDS", 0.3):
            self.assertIn("took longer", s.fetch(self.site().root + "/drip").error)

    def test_unwritable_json_is_exit_1(self):
        with tempfile.NamedTemporaryFile() as f:
            code, out, err = self.command(self.site().root, "--sample", 0, "--json", f.name + "/x.json")
        self.assertEqual(code, 1)
        self.assertIn("# SEO baseline", out)


if __name__ == "__main__":
    unittest.main()
