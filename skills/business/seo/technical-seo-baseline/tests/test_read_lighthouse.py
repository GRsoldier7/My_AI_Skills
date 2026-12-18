"""Tests with small MADE-UP Lighthouse reports. No number here was measured on a real site."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import read_lighthouse as r  # noqa: E402

URL = "https://example.com/"
SIM = {"rttMs": 150, "throughputKbps": 1638.4, "cpuSlowdownMultiplier": 4}


def report(n, lcp=3000, cls=0.05, tbt=100, inp=None, parts=(600, 1500, 700, 200), **more):
    """A made-up report. n makes each run different."""
    def metric(value):
        return {"score": 0.5, "scoreDisplayMode": "numeric", "numericValue": value}
    audits = {"largest-contentful-paint": metric(lcp), "cumulative-layout-shift": metric(cls), "total-blocking-time": metric(tbt)}
    if inp is not None:
        audits["interaction-to-next-paint"] = metric(inp)
    if parts:
        table = [{"subpart": k, "label": "made up", "duration": v} for k, v in zip(r.PARTS, parts) if v is not None]
        audits["lcp-breakdown-insight"] = {"details": {"type": "list", "items": [
            {"type": "table", "items": table}, {"type": "node", "selector": "main > img.hero"}]}}
    out = {"made_up": "test data, not a measurement", "lighthouseVersion": "13.8.0", "requestedUrl": URL, "finalDisplayedUrl": URL,
           "fetchTime": "2026-01-01T00:00:%02dZ" % n, "gatherMode": "navigation", "audits": audits,
           "configSettings": {"formFactor": "mobile", "throttlingMethod": "simulate", "throttling": dict(SIM)}}
    out.update(more)
    return out


class Reports(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.count = Path(folder.name), 0

    def save(self, *reports):
        files = []
        for item in reports:
            self.count += 1
            files.append(str(self.folder / ("made-up-%d.json" % self.count)))
            Path(files[-1]).write_text(item if isinstance(item, str) else json.dumps(item), encoding="utf-8")
        return files

    def go(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = r.main(list(argv))
            except SystemExit as e:
                code = e.code
        self.err = err.getvalue()
        return code, out.getvalue()

    def data(self, *argv):
        code, out = self.go(*argv, "--json")
        self.assertEqual(code, 0, self.err)
        return json.loads(out)

    def test_median_and_range(self):
        files = self.save(report(1, 3400, 0.02), report(2, 2700, 0.30), report(3, 2900, 0.05))
        got = self.data(*files)["metrics"]
        self.assertEqual([got["LCP"][k] for k in ("median", "min", "max")], [2900, 2700, 3400])
        self.assertEqual(got["CLS"]["median"], 0.05)
        text = self.go(*files)[1]
        self.assertIn("LCP: 2900 ms (range 2700 ms to 3400 ms)", text)
        self.assertIn("INP: unavailable", text)
        self.assertNotIn("fewer than", text)

    def test_missing_data_is_unavailable_never_zero(self):
        bare = report(1)
        bare["audits"] = {"largest-contentful-paint": {"scoreDisplayMode": "error", "numericValue": 0},
                          "total-blocking-time": {"numericValue": True}, "cumulative-layout-shift": {"numericValue": None}}
        text = self.go(*self.save(bare))[1]
        for line in ("LCP: unavailable", "CLS: unavailable", "TBT: unavailable", "INP: unavailable",
                     "Largest cause of LCP: unavailable", "Agent-readiness checks:\nunavailable"):
            self.assertIn(line, text)
        self.assertNotIn("score", text.lower())

    def test_metric_missing_in_one_run(self):
        short = report(2)
        del short["audits"]["total-blocking-time"]
        text = self.go(*self.save(report(1), short, report(3)))[1]
        self.assertIn("unavailable in 1 of 3 runs", text)

    def test_inp_when_present(self):
        self.assertEqual(self.data(*self.save(report(1, inp=240)))["metrics"]["INP"]["median"], 240)

    def test_largest_cause(self):
        files = self.save(report(1), report(2), report(3, parts=(2000, 100, 100, 100)))
        got = self.data(*files)
        self.assertEqual((got["lcp_largest"], got["lcp_element"]), ("resourceLoadDelay", ["main > img.hero"]))
        self.assertIn("not the same in every run", self.go(*files)[1])

    def test_text_element_has_two_parts(self):
        files = self.save(report(1, parts=(200, None, None, 900)))
        self.assertEqual(self.data(*files)["lcp_largest"], "elementRenderDelay")
        self.assertIn("normal when the element is text", self.go(*files)[1])

    def test_older_report_shapes(self):
        old = report(1, parts=None)
        old["audits"]["largest-contentful-paint-element"] = {"details": {"type": "list", "items": [
            {"type": "table", "items": [{"node": {"type": "node", "selector": "img"}}]},
            {"type": "table", "items": [{"phase": "TTFB", "timing": 300}, {"phase": "Load Delay", "timing": 100},
                                        {"phase": "Load Time", "timing": 1900}, {"phase": "Render Delay", "timing": 50}]}]}}
        got = self.data(*self.save(old))
        self.assertEqual((got["lcp_largest"], got["lcp_element"]), ("resourceLoadDuration", ["img"]))
        mid = report(1, parts=None)
        mid["audits"]["lcp-phases-insight"] = {"details": {"items": [{"items": [{"phase": "timeToFirstByte", "duration": 900}]}]}}
        self.assertEqual(self.data(*self.save(mid))["lcp_largest"], "timeToFirstByte")

    def test_agent_checks_are_a_fraction(self):
        one = report(1, categories={"performance": {"title": "Performance", "auditRefs": []}, "agentic-browsing": {
            "title": "Agentic Browsing", "score": 0.18, "auditRefs": [
                {"id": i, **more} for i, more in (("ok", {}), ("bad", {}), ("broke", {}), ("by-hand", {}), ("not-here", {}),
                                                  ("note", {}), ("secret", {"group": "hidden"}), ("lost", {}))]}})
        one["audits"].update({"ok": {"score": 0.9, "scoreDisplayMode": "numeric"}, "bad": {"score": 0, "scoreDisplayMode": "binary"},
                              "broke": {"score": None, "scoreDisplayMode": "error"}, "by-hand": {"scoreDisplayMode": "manual"},
                              "not-here": {"scoreDisplayMode": "notApplicable"}, "note": {"scoreDisplayMode": "informative"},
                              "secret": {"score": 1, "scoreDisplayMode": "binary"}})
        text = self.go(*self.save(one))[1]
        self.assertIn("Agentic Browsing: 1 of 3 passed", text)
        self.assertIn("failed: bad, broke", text)
        self.assertIn("not in the report: lost", text)
        self.assertNotIn("0.18", text)

    def compare(self, before, after):
        return ["--before", *self.save(*before), "--after", *self.save(*after)]

    def test_before_and_after(self):
        argv = self.compare([report(1, 4000), report(2, 4200), report(3, 4400)], [report(4, 2500), report(5, 2600), report(6, 2400)])
        got = self.data(*argv)["change"]
        self.assertEqual(got["LCP"], {"change": -1700, "verdict": "lower in every run"})
        self.assertIn("overlap", got["TBT"]["verdict"])
        self.assertEqual(got["INP"]["verdict"], "unavailable")
        self.assertIn("LCP: -1700 ms, lower in every run", self.go(*argv)[1])

    def test_one_run_each_is_not_judged(self):
        got = self.data(*self.compare([report(1, 4000)], [report(2, 1000)]))
        self.assertEqual(got["change"]["LCP"]["verdict"], "too few runs to judge")

    def test_unlike_runs_are_refused(self):
        def setup(**kw):
            return {"configSettings": {"formFactor": "mobile", "throttlingMethod": "simulate", "throttling": dict(SIM), **kw}}
        for word, more in (("final URL", {"finalDisplayedUrl": URL + "other"}), ("requested URL", {"requestedUrl": "http://example.com/"}),
                           ("form factor", setup(formFactor="desktop")), ("throttling", setup(throttlingMethod="devtools")),
                           ("throttling", setup(throttling={**SIM, "cpuSlowdownMultiplier": 1})), ("form factor", setup(formFactor=None)),
                           ("mode", {"gatherMode": "timespan"})):
            for argv in (self.compare([report(1)], [report(2, **more)]), self.save(report(1), report(2, **more))):
                code, out = self.go(*argv)
                self.assertEqual((code, out), (2, ""), word)
                self.assertIn(word, self.err)

    def test_same_run_twice_is_refused(self):
        self.assertEqual(self.go(*self.save(report(1), report(1)))[0], 2)

    def test_bad_input_is_exit_2(self):
        for bad in ("not json", "[]", "{}", '{"audits": {}}', "[" * 100000, report(1, runtimeError={"code": "NO_FCP"}),
                    report(1, fetchTime={}, categories={"agent": {"auditRefs": [{"id": []}]}})):
            self.assertEqual(self.go(*self.save(bad))[0], 2, str(bad)[:50])
        self.assertEqual(self.go(str(self.folder / "none.json"))[0], 2)
        for argv in ([], ["--before", "a.json"], ["a.json", "--before", "b.json", "--after", "c.json"]):
            self.assertEqual(self.go(*argv)[0], 2)

    def test_pagespeed_api_answer(self):
        self.assertEqual(self.data(*self.save({"lighthouseResult": report(1)}))["metrics"]["LCP"]["median"], 3000)


if __name__ == "__main__":
    unittest.main()
