#!/usr/bin/env python3
"""Offline tests for lookup.py. Run: python3 -I test_lookup.py"""
import datetime as dt, io, os, sys, unittest
from contextlib import redirect_stderr, redirect_stdout
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lookup as L


def hrs(rows):
    t = dt.datetime(2026, 5, 1, tzinfo=dt.timezone.utc)
    return [{"t": t + dt.timedelta(hours=i), "temp": a, "dew": b, "pop": c, "wind": d} for i, (a, b, c, d) in enumerate(rows)]


class T(unittest.TestCase):
    def test_private(self):
        for bad in ("1FTEW1E50JFA12345", "123 Main Street", "a@b.com", "615-555-0100", "45 Old Mill Rd"):
            with self.assertRaises(L.LookupFailed): L.private(bad)
        for ok in ("Kidde 2040-DSR", "GE dishwasher GDT665", "2018 f-150", "Honeywell Vista 20P", "24 in cooktop"):
            L.private(ok)

    def test_hosts(self):
        for u in ("http://api.weather.gov/x", "https://example.com/", "https://api.weather.gov.evil.com/", "file:///etc/passwd"):
            with self.assertRaises(L.LookupFailed): L.get(u)

    def test_spans(self):
        r = L.spans([{"validTime": "2026-12-21T04:00:00+00:00/P1DT2H", "value": 5}, {"validTime": "2026-12-22T06:00:00+00:00/PT1H", "value": None}])
        self.assertEqual(r[0][1] - r[0][0], dt.timedelta(hours=26)); self.assertEqual(len(r), 1)
        self.assertEqual(L.at(r, r[0][0]), 5); self.assertIsNone(L.at(r, r[0][1]))

    def test_windows(self):
        good, wet, cold, damp, gap = (60, 40, 10, 5), (60, 40, 50, 5), (30, 20, 0, 5), (60, 57, 0, 5), (60, 40, None, 5)
        w = lambda rows, need=3, wind=None: [len(x) for x in L.find_windows(hrs(rows), 50, 85, 20, 5, wind, need)]
        self.assertEqual(w([good] * 4 + [wet] + [good] * 3), [4, 3])
        for bad in (wet, cold, damp, gap): self.assertEqual(w([good, good, bad, good, good]), [])
        self.assertEqual(w([(60, 40, 0, 30)] * 4, wind=15), [])

    def test_no_match_is_not_safe(self):
        L.get, old = (lambda u: []), L.get
        try:
            o = io.StringIO()
            with redirect_stdout(o): self.assertEqual(L.main(["recall", "zzz"]), 0)
            self.assertIn("No match is not proof", o.getvalue())
        finally: L.get = old

    def test_words_out_of_order(self):
        hit = {"RecallID": 1, "Title": "Kidde Recalls TruSense Smoke Alarms", "RecallDate": "2021-05-06"}
        miss = {"RecallID": 2, "Title": "Kidde Recalls Extinguishers", "Products": [{"Name": "Fire extinguisher"}]}
        L.get, old = (lambda u: [hit, miss] if u.endswith("RecallTitle=Kidde") else []), L.get
        try:
            o = io.StringIO()
            with redirect_stdout(o): self.assertEqual(L.main(["recall", "Kidde smoke alarm"]), 0)
            self.assertIn("1 found", o.getvalue()); self.assertNotIn("Extinguishers", o.getvalue())
        finally: L.get = old

    def test_low_after_the_work(self):
        t0 = L.dt.datetime(2026, 5, 1)
        hrs = [{"t": t0 + L.dt.timedelta(hours=i), "temp": 60 if i != 60 else 30, "dew": 40, "pop": 0, "wind": 1} for i in range(120)]
        ok = [i for i, h in enumerate(L.stays_warm(hrs, 35, 48)) if h["temp"] is not None]
        self.assertEqual((ok[0], ok[11], ok[12], ok[-1]), (0, 11, 61, 71))

    def test_state_codes(self):
        self.assertEqual(len(L.STATES), 51); self.assertEqual(L.STATES["TN"], "Tennessee")

    def test_format_change_fails_loud(self):
        L.get, old = (lambda u: "text"), L.get
        try:
            e = io.StringIO()
            with redirect_stderr(e): self.assertEqual(L.main(["vehicle", "2018", "ford", "f-150"]), 3)
            self.assertIn("not checked", e.getvalue())
        finally: L.get = old


if __name__ == "__main__":
    unittest.main()
