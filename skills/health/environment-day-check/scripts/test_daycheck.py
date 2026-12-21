"""Offline tests: python3 -I test_daycheck.py   (add --live for real calls)"""
import contextlib, importlib.util, io, json, pathlib, sys, unittest
from unittest import mock
S = importlib.util.spec_from_file_location("daycheck", pathlib.Path(__file__).with_name("daycheck.py"))
d = importlib.util.module_from_spec(S); S.loader.exec_module(d)


def run(*a):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        code = d.main(list(a))
    return code, b.getvalue()


RSS = b"<rss><channel><item><title>Level 1 - Global Measles</title><description>x</description><link>l</link><pubDate>Wed, 16 Dec 2026 05:00:00 GMT</pubDate></item><item><title>Level 2 - Fever in Niger</title><description>y</description><link>m</link></item></channel></rss>"


class T(unittest.TestCase):
    def test_bands_at_the_edges(self):
        for v, w in ((50, "Good"), (51, "Moderate"), (100, "Moderate"), (101, "Sensitive"), (150, "Sensitive"), (151, "Unhealthy (red)"), (201, "Very"), (301, "Hazardous")):
            self.assertIn(w, d.band(v))

    def test_address_is_refused_before_sending(self):
        with mock.patch.object(d, "get", side_effect=AssertionError("sent")):
            for p in ("12 Main St, Denver, CO", "80202", "Denver"):
                self.assertEqual(run("outside", "--place", p)[0], 2, p)
            self.assertEqual(run("travel", "--country", "x@y.z")[0], 2)

    def test_country_name_is_whole_word_and_global_is_kept(self):
        with mock.patch.object(d, "get", return_value=RSS):
            out = run("travel", "--country", "Nigeria")[1]
            self.assertIn("naming Nigeria: 0 of 2", out); self.assertIn("Global Measles", out); self.assertNotIn("Niger\n", out)
            self.assertIn("naming Niger: 1 of 2", run("travel", "--country", "Niger")[1])

    def test_empty_feed_is_a_failure(self):
        with mock.patch.object(d, "get", return_value=b"<rss/>"):
            self.assertEqual(run("travel", "--country", "Kenya")[0], 1)

    def test_a_dead_source_is_named(self):
        def g(url):
            if "geocoding" in url:
                return json.dumps({"results": [{"name": "Denver", "admin1": "Colorado", "latitude": 39.739, "longitude": -104.985}]}).encode()
            self.assertNotIn("36.16", url)
            raise d.LookupFailed("down")
        with mock.patch.object(d, "get", side_effect=g):
            code, out = run("outside", "--place", "Denver, CO")
            self.assertEqual(code, 1); self.assertEqual(out.count("NOT CHECKED"), 2)


class Live(unittest.TestCase):
    def test_live(self):
        code, out = run("outside", "--place", "Denver, CO")
        self.assertEqual(code, 0, out); self.assertIn("AQI", out); self.assertIn("Official alerts", out)
        self.assertEqual(run("travel", "--country", "India")[0], 0)


if __name__ == "__main__":
    live = "--live" in sys.argv
    if live: sys.argv.remove("--live")
    else: del Live
    unittest.main()
