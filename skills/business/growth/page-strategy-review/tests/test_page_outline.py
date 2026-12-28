"""Run from the skill folder: python3 -B -m unittest discover -s tests"""

import contextlib
import io
import json
import re
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent / "scripts"))

import page_outline as po  # noqa: E402

FAULTS = TESTS / "blind" / "page-one.html"
CLEAN = TESTS / "blind" / "page-two.html"
KEY = TESTS / "blind" / "answer-key.md"
MALFORMED = TESTS / "fixtures" / "malformed.html"
SCRIPT_BUILT = TESTS / "fixtures" / "script_built.html"


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = po.main([str(arg) for arg in args])
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


def outline(path):
    code, out, err = run(path, "--json")
    assert code == 0, err
    return json.loads(out)


def of(body):
    return po.build_outline(f"<html><body>{body}</body></html>")


class FaultPage(unittest.TestCase):
    def setUp(self):
        self.data = outline(FAULTS)

    def test_words_and_headings(self):
        self.assertEqual(self.data["title"], "Northfold Automation")
        self.assertEqual(self.data["total_words"], 284)
        self.assertEqual((self.data["menu_words"], self.data["footer_words"]), (4, 18))
        self.assertEqual([s["level"] for s in self.data["sections"]], [1, 2, 3, 3, 3, 2, 2, 2, 2])
        self.assertEqual([s["words"] for s in self.data["sections"]], [18, 27, 17, 14, 14, 18, 28, 39, 41])

    def test_word_total_adds_up(self):
        headings = sum(po.count_words(s["heading"]) for s in self.data["sections"])
        under = sum(s["words"] for s in self.data["sections"])
        extra = self.data["menu_words"] + self.data["footer_words"] + self.data["words_before_first_heading"]
        self.assertEqual(headings + under + extra, self.data["total_words"])

    def test_labels(self):
        self.assertEqual(len(self.data["controls"]), 12)
        self.assertEqual(self.data["vague_labels"], ["Learn more"] * 3)
        self.assertEqual(self.data["repeated_labels"], [{"label": "Learn more", "uses": 3, "targets": 3}])

    def test_form(self):
        origins = [f["label_from"] for f in self.data["fields"]]
        self.assertEqual(origins, ["placeholder only"] * 3 + ["label"])
        self.assertEqual([f["required"] for f in self.data["fields"]], [True, True, True, False])
        self.assertEqual(self.data["pre_ticked"], ["Send me offers and news by email"])

    def test_pressure_and_claims(self):
        self.assertEqual(
            self.data["pressure_text"], [{"text": "Launch offer ends in 02:14:33", "why": "running clock"}]
        )
        self.assertEqual(
            self.data["claims_to_check"],
            [{"text": "Our clients cut admin costs by 73%.", "kind": "percentage", "mark": "check"}],
        )
        self.assertEqual(self.data["notes"], [])

    def test_key_lists_ten_faults_that_are_on_this_page_only(self):
        rows = re.findall(r"^\| (\d+) \|[^|]+\| ([^|]+) \| ([0-4]) \|", KEY.read_text(encoding="utf-8"), re.M)
        self.assertEqual([int(number) for number, _, _ in rows], list(range(1, 11)))
        faults, clean = FAULTS.read_text(encoding="utf-8"), CLEAN.read_text(encoding="utf-8")
        for _, quote, _ in rows:
            self.assertIn(quote, faults)
            self.assertNotIn(quote, clean)


class CleanPage(unittest.TestCase):
    def test_nothing_flagged(self):
        data = outline(CLEAN)
        self.assertEqual(data["total_words"], 296)
        self.assertEqual(len(data["sections"]), 6)
        self.assertEqual(len(data["controls"]), 10)
        self.assertEqual([f["label_from"] for f in data["fields"]], ["label"] * 4)
        for key in ("repeated_labels", "vague_labels", "pre_ticked", "pressure_text", "claims_to_check", "notes"):
            self.assertEqual(data[key], [], key)


class BrokenPages(unittest.TestCase):
    def test_malformed(self):
        data = outline(MALFORMED)
        self.assertEqual(data["total_words"], 27)
        self.assertEqual(
            [(s["level"], s["heading"], s["words"]) for s in data["sections"]],
            [(1, "First heading", 5), (2, "Second heading", 0), (2, "Third heading", 16)],
        )
        self.assertEqual([c["label"] for c in data["controls"]], ["Read more", "Read more", "Odd link", "Submit"])
        self.assertEqual(len(data["vague_labels"]), 3)
        self.assertEqual(len(data["fields"]), 5)
        self.assertEqual(len(data["pre_ticked"]), 1)
        self.assertEqual(len(data["claims_to_check"]), 1)
        self.assertNotIn("secret", json.dumps(data))

    def test_page_built_by_scripts_warns(self):
        data = outline(SCRIPT_BUILT)
        self.assertEqual(data["total_words"], 0)
        self.assertEqual(data["sections"], [])
        self.assertEqual(len(data["notes"]), 1)
        self.assertIn("built by scripts", data["notes"][0])
        _, out, _ = run(SCRIPT_BUILT)
        self.assertIn("NOTE: Only 0 visible words", out)


class Rules(unittest.TestCase):
    def test_hidden_text_is_skipped(self):
        for body in (
            "<p hidden>x</p>", "<p style='display:none'>x</p>", "<p style='visibility: hidden'>x</p>",
            "<template><p>x</p></template>", "<script>x</script>", "<style>x</style>",
            "<noscript>x</noscript>", "<dialog>x</dialog>", "<div hidden><h2>x</h2><a href=/a>x</a></div>",
        ):
            data = of(body)
            self.assertEqual((data["total_words"], data["sections"], data["controls"]), (0, [], []), body)
        self.assertEqual(of("<dialog open>x</dialog>")["total_words"], 1)

    def test_label_sources(self):
        data = of(
            "<form><label for=a>One</label><input id=a><label>Two <select></select></label>"
            "<span id=c>Three</span><input aria-labelledby=\"c\"><input aria-label=Four>"
            "<input placeholder=Five><input title=Six><input><input type=hidden></form>"
        )
        self.assertEqual(
            [(f["label"], f["label_from"]) for f in data["fields"]],
            [
                ("One", "label"), ("Two", "label"), ("Three", "label"), ("Four", "aria-label only"),
                ("Five", "placeholder only"), ("Six", "title only"), ("", "no label"),
            ],
        )

    def test_chosen_radio_is_not_a_pre_ticked_box(self):
        self.assertEqual(of("<input type=radio checked>")["pre_ticked"], [])

    def test_claims_found(self):
        for text in (
            "Cuts errors by 40 percent.", "3x more bookings", "Trusted by 1,200 happy customers", "Rated 4.9/5",
            "Save 6 hours a week", "20 years of experience", "The #1 tool", "Set up in 5 minutes",
            "Studies show 80% agree",
        ):
            self.assertEqual(len(of(f"<p>{text}</p>")["claims_to_check"]), 1, text)

    def test_plain_numbers_are_not_claims(self):
        for text in (
            "$49 a month", "Call 555 0100", "Open 9 to 5", "Since 2019", "3 steps for teams",
            "Up to 10 users", "Plus 20% VAT", "Version 2.1", "A 20-minute call",
        ):
            self.assertEqual(of(f"<p>{text}</p>")["claims_to_check"], [], text)

    def test_nearby_source_clears_the_mark(self):
        claim = "Errors fell by 40%."
        for body in (
            f"<p>{claim} <a href=/method>See the count</a></p>", f"<p>{claim}</p><p>Source: our 2026 log.</p>",
            f"<p>{claim} [1]</p>", f"<h2>{claim}</h2><p>Text <a href=/method>the count</a></p>",
            f"<p>{claim} <cite>Trade report</cite></p>",
        ):
            self.assertEqual(of(body)["claims_to_check"], [], body)

    def test_button_or_contact_link_is_not_a_source(self):
        claim = "Errors fell by 40%."
        for body in (
            f"<p>{claim} <a class=btn href=/buy>Buy</a></p>", f"<p>{claim} <a href=mailto:hello@example.com>Mail</a></p>",
            f"<p>{claim}</p><h2>Next</h2><p>Source: other.</p>",
        ):
            self.assertEqual(len(of(body)["claims_to_check"]), 1, body)

    def test_pressure_text(self):
        for text in (
            "Only 3 left", "Only 2 seats remaining", "12 people are viewing this", "2 days, 4 hours",
            "Sale ends tonight", "Last chance", "5 spots left",
        ):
            self.assertEqual(len(of(f"<p>{text}</p>")["pressure_text"]), 1, text)
        self.assertEqual(of("<p>The trial ends after 14 days.</p>")["pressure_text"], [])
        self.assertEqual(len(of("<div id=countdown></div>")["pressure_text"]), 1)

    def test_same_button_twice_is_one_target(self):
        data = of("<a href=/book>Book</a><p>x</p><a href=/book/>Book</a>")
        self.assertEqual(data["repeated_labels"], [{"label": "Book", "uses": 2, "targets": 1}])

    def test_button_inside_link_is_one_control(self):
        self.assertEqual(len(of("<a href=/a><button>Book</button></a>")["controls"]), 1)

    def test_image_text_names_links_and_headings(self):
        data = of("<h1><img alt='Firm name'></h1><a href=/a><img alt=Home></a><a href=/b></a>")
        self.assertEqual(data["sections"][0]["heading"], "Firm name")
        self.assertEqual([c["label"] for c in data["controls"]], ["Home", ""])
        self.assertTrue(any("no words" in note for note in data["notes"]))

    def test_menu_headings_do_not_take_page_words(self):
        data = of("<nav><h3>Menu</h3></nav><p>one two</p><h1>Page</h1><p>three</p><footer><h3>Firm</h3></footer>")
        self.assertEqual(data["sections"], [{"level": 1, "heading": "Page", "words": 1}])
        self.assertEqual(data["words_before_first_heading"], 2)

    def test_control_characters_are_removed(self):
        data = of("<h1>Safe\x1b[31m‮ text</h1>")
        self.assertEqual(data["sections"][0]["heading"], "Safe[31m text")


class FileInput(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def fails(self, source, words):
        code, out, err = run(source)
        self.assertEqual((code, out), (2, ""))
        self.assertIn(words, err)
        self.assertEqual(err.count("\n"), 1)

    def write(self, data):
        path = self.folder / "page.html"
        path.write_bytes(data)
        return path

    def test_bad_files(self):
        self.fails(self.folder / "none.html", "file not found")
        self.fails(self.folder, "folder")
        self.fails(self.write(b"  \n"), "empty")
        self.fails(self.write(b"\x89PNG\x00\x00\x01"), "not an HTML")
        self.fails(self.write(b"plain words"), "no HTML tags")
        with mock.patch.object(po, "MAX_BYTES", 10):
            self.fails(self.write(b"<p>more than ten bytes</p>"), "larger than")

    def test_endless_nesting_is_refused(self):
        self.fails(self.write(b"<div>" * 2000), "nested")

    def test_no_argument_is_exit_2(self):
        self.assertEqual(run()[0], 2)

    def test_encodings(self):
        for data in (
            "<p>Grüße</p>".encode(), "<meta charset=latin-1><p>Grüße</p>".encode("latin-1"),
            "<p>Grüße</p>".encode("utf-16"), b"<meta charset=nonsense>" + "<p>Grüße</p>".encode(),
        ):
            self.assertEqual(outline(self.write(data))["first_words"], "Grüße")


class Site(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *args):
        pass

    def answer(self, code=200, kind="text/html; charset=utf-8", body=b"", **headers):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        Site.seen.append((self.command, self.path))
        if self.path == "/page":
            self.answer(body=FAULTS.read_bytes())
        elif self.path == "/moved":
            self.answer(302, Location="/page")
        elif self.path == "/loop":
            self.answer(302, Location="/loop")
        elif self.path == "/to-file":
            self.answer(302, Location="file:///etc/hostname")
        elif self.path == "/to-ftp":
            self.answer(302, Location="ftp://127.0.0.1/a")
        elif self.path == "/pdf":
            self.answer(kind="application/pdf", body=b"%PDF-1.7")
        elif self.path == "/slow":
            time.sleep(1.5)
        else:
            self.answer(404, body=b"<p>gone</p>")

    do_POST = do_HEAD = do_GET


class UrlInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        no_proxy = mock.patch.dict("os.environ", {"no_proxy": "*"})
        no_proxy.start()
        cls.addClassCleanup(no_proxy.stop)
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        Site.seen.clear()

    def fails(self, source, words):
        code, out, err = run(source)
        self.assertEqual((code, out), (2, ""))
        self.assertIn(words, err)

    def test_reads_a_page_with_one_get(self):
        data = outline(f"{self.base}/page")
        self.assertEqual(data["total_words"], 284)
        self.assertEqual(data["repeated_labels"][0]["targets"], 3)
        self.assertEqual(Site.seen, [("GET", "/page")])

    def test_follows_a_redirect(self):
        self.assertEqual(outline(f"{self.base}/moved")["total_words"], 284)

    def test_bad_answers(self):
        self.fails(f"{self.base}/none", "404")
        self.fails(f"{self.base}/pdf", "application/pdf")
        self.fails(f"{self.base}/loop", "302")
        self.fails(f"{self.base}/to-file", "not allowed")
        self.fails(f"{self.base}/to-ftp", "only http and https")

    def test_size_and_time_limits(self):
        with mock.patch.object(po, "MAX_BYTES", 100):
            self.fails(f"{self.base}/page", "larger than")
        with mock.patch.object(po, "STEP_SECONDS", 0.2):
            self.fails(f"{self.base}/slow", "no answer within")
        with mock.patch.object(po, "TOTAL_SECONDS", 0.2):
            self.fails(f"{self.base}/slow", "took longer than")

    def test_refused_urls_send_nothing(self):
        for url, words in (
            ("ftp://example.com/a", "only http and https"), ("file:///etc/hostname", "only http and https"),
            ("http://", "no host"), ("http://user:" + "pa" + "ss" + "@127.0.0.1/", "password"), ("http://127.0.0.1:bad/", "not a valid URL"),
        ):
            self.fails(url, words)
        self.assertEqual(Site.seen, [])

    def test_public_page_may_not_redirect_to_a_private_address(self):
        with self.assertRaisesRegex(po.InputError, "private network"):
            po.SafeRedirect(False).redirect_request(None, None, 302, "", {}, "http://127.0.0.1/")


if __name__ == "__main__":
    unittest.main()
