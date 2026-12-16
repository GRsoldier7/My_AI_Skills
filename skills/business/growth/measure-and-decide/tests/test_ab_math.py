"""Tests for ab_math.py. The checks in Independent use other methods than the script."""
import contextlib
import io
import json
import math
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ab_math as m  # noqa: E402


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = m.main(list(args))
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


class Proofs(unittest.TestCase):
    def test_1_sample_sizes(self):
        self.assertIn("17,943 visitors per version", run("size", "--rate", "4%", "--lift", "15%")[1])
        self.assertIn("25,740 visitors per version", run("size", "--rate", "6%", "--lift", "10%")[1])

    def test_2_split(self):
        code, text, _ = run("split", "--a", "17990", "--b", "17954")
        self.assertEqual(code, 0)
        self.assertIn("Split looks fine", text)
        code, text, _ = run("split", "--a", "18102", "--b", "17402")
        self.assertEqual(code, 1)
        self.assertIn("SPLIT BROKEN", text)

    def test_3_low_traffic_is_not_testable(self):
        code, text, _ = run("verdict", "--visitors", "1400", "--rate", "6%", "--lift", "10%")
        self.assertEqual(code, 0)
        self.assertEqual(text.splitlines()[0], "NOT TESTABLE")
        self.assertIn("37 weeks", text)

    def test_4_zero_and_small_counts(self):
        code, text, _ = run("result", "--a", "0/50", "--b", "0/50")
        self.assertEqual(code, 0)
        self.assertIn("No clear difference", text)
        out = m.compare(1, 40, 4, 41)
        self.assertEqual(out["reading"], "no clear difference")
        self.assertGreater(out["high"] - out["low"], 0.15)
        self.assertLess(out["low"], 0)
        self.assertGreater(out["high"], 0)


# ---------- the same answers by other roads ----------

def slow_z(tail):
    """Normal cut-off found by bisection on erfc."""
    low, high = 0.0, 10.0
    for _ in range(100):
        mid = (low + high) / 2
        low, high = (mid, high) if math.erfc(mid / math.sqrt(2)) / 2 > tail else (low, mid)
    return low


def power_at(n, p, q):
    """Chance that the pooled test passes the upper cut-off with n per version."""
    mean = (p + q) / 2
    cut = slow_z(0.025) * math.sqrt(2 * mean * (1 - mean) / n)
    spread = math.sqrt((p * (1 - p) + q * (1 - q)) / n)
    return math.erfc((cut - abs(q - p)) / spread / math.sqrt(2)) / 2


def wilson_by_search(x, n, z, upper):
    """The rate at which the observed count sits exactly z standard errors away."""
    seen = x / n
    low, high = (seen, 1.0) if upper else (0.0, seen)
    for _ in range(200):
        mid = (low + high) / 2
        outside = n * (seen - mid) ** 2 > z * z * mid * (1 - mid)
        if outside == upper:
            high = mid
        else:
            low = mid
    return (low + high) / 2


def exact_midp(a, na, b, nb):
    ways = {k: math.comb(na, k) * math.comb(nb, a + b - k)
            for k in range(0, na + 1) if 0 <= a + b - k <= nb}
    if len(ways) == 1:
        return 1.0
    as_rare = sum(w for w in ways.values() if w <= ways[a])
    return float((Fraction(as_rare) - Fraction(ways[a], 2)) / math.comb(na + nb, a + b))


class Independent(unittest.TestCase):
    def test_sample_size_is_the_first_that_reaches_the_power(self):
        for p, lift in ((.04, .15), (.06, .10), (.01, .20), (.03, .20), (.02, .50), (.06, .30), (.06, -.2)):
            n = m.sample_size(p, lift)
            with self.subTest(p=p, lift=lift):
                self.assertGreaterEqual(power_at(n, p, p * (1 + lift)), 0.80 - 1e-9)
                self.assertLess(power_at(n - 1, p, p * (1 + lift)), 0.80)

    def test_ranges(self):
        z = slow_z(0.025)
        for a, na, b, nb in ((716, 17990, 811, 17954), (1, 40, 4, 41), (0, 50, 3, 50), (50, 50, 48, 50)):
            la, ua = (wilson_by_search(a, na, z, u) for u in (False, True))
            lb, ub = (wilson_by_search(b, nb, z, u) for u in (False, True))
            gap = b / nb - a / na
            low = gap - math.sqrt((b / nb - lb) ** 2 + (ua - a / na) ** 2)
            high = gap + math.sqrt((ub - b / nb) ** 2 + (a / na - la) ** 2)
            got = m.newcombe(a, na, b, nb)
            with self.subTest(a=a, b=b):
                self.assertAlmostEqual(got[0], low, places=7)
                self.assertAlmostEqual(got[1], high, places=7)

    def test_published_range(self):
        # Newcombe 1998, method 10: 56/70 against 48/80 gives 0.0524 to 0.3339.
        low, high = m.newcombe(48, 80, 56, 70)
        self.assertAlmostEqual(low, 0.0524, places=4)
        self.assertAlmostEqual(high, 0.3339, places=4)

    def test_midp_against_whole_numbers(self):
        for case in ((0, 50, 3, 50), (1, 40, 4, 41), (0, 9, 9, 9), (2, 7, 5, 30), (0, 5, 0, 5), (3, 3, 4, 4)):
            with self.subTest(case=case):
                self.assertAlmostEqual(m.midp_test(*case), exact_midp(*case), places=9)

    def test_split_value(self):
        self.assertAlmostEqual(m.split_check(17990, 17954)["p_value"], 0.8494, places=4)
        self.assertAlmostEqual(m.split_check(18102, 17402)["p_value"], 0.0002032, places=7)

    def test_undo_count_against_whole_numbers(self):
        def tail(k, before):
            total = before + k
            return Fraction(sum(math.comb(total, i) for i in range(k + 1)), 2 ** total)
        for before in (5, 7, 20, 84, 336):
            k = m.undo_count(before)
            with self.subTest(before=before):
                self.assertLessEqual(tail(k, before), Fraction(1, 20))
                self.assertGreater(tail(k + 1, before), Fraction(1, 20))
        self.assertIsNone(m.undo_count(0))
        self.assertIsNone(m.undo_count(4))


class Behaviour(unittest.TestCase):
    def test_detectable_lift_is_the_edge(self):
        lift = m.detectable_lift(.06, 5600)
        self.assertLessEqual(m.sample_size(.06, lift), 5600)
        self.assertGreater(m.sample_size(.06, lift * .99), 5600)

    def test_verdict_agrees_with_detectable_lift(self):
        for visitors in (200, 1400, 5000, 12000, 60000):
            for rate in (.005, .06, .4):
                for lift in (.05, .2, .5, 1.0):
                    out = m.decide(visitors, rate, lift)
                    fits = out["detectable_lift"] is not None and out["detectable_lift"] <= lift + 1e-9
                    with self.subTest(visitors=visitors, rate=rate, lift=lift):
                        self.assertEqual(out["verdict"] == "TEST", fits)

    def test_verdict_says_test(self):
        code, text, _ = run("verdict", "--visitors", "9,000", "--rate", "0.06", "--lift", "20%")
        self.assertEqual((code, text.splitlines()[0]), (0, "TEST"))
        self.assertNotIn("Undo", text)

    def test_zero_rate_and_zero_visitors(self):
        for visitors, rate in (("1400", "0%"), ("0", "6%"), ("0", "0"), ("1", "0.5%")):
            code, text, _ = run("verdict", "--visitors", visitors, "--rate", rate, "--lift", "10%")
            with self.subTest(visitors=visitors, rate=rate):
                self.assertEqual((code, text.splitlines()[0]), (0, "NOT TESTABLE"))

    def test_weeks_never_under_two(self):
        self.assertEqual(m.weeks_needed(100, 100000), 2)
        self.assertEqual(m.weeks_needed(3112, 1400), 5)

    def test_result_is_held_back(self):
        code, text, _ = run("result", "--a", "20/1000", "--b", "45/1000", "--planned", "5000")
        self.assertEqual(code, 0)
        self.assertIn("TOO EARLY", text)
        self.assertNotIn("is higher", text)
        code, text, _ = run("result", "--a", "716/18102", "--b", "911/17402", "--json")
        out = json.loads(text)
        self.assertEqual((code, out["usable"], out["reading"]), (1, False, "do not read"))

    def test_slightly_uneven_finished_test_is_not_early(self):
        self.assertNotIn("TOO EARLY", run("result", "--a", "716/17990", "--b", "811/17900",
                                          "--planned", "17943")[1])

    def test_before_after_is_never_proof(self):
        code, text, _ = run("result", "--a", "330/5600", "--b", "290/7100", "--before-after")
        self.assertEqual(code, 0)
        self.assertTrue(text.startswith("OBSERVATION, NOT PROOF"))
        self.assertNotIn("SPLIT", text)

    def test_swapping_versions_mirrors_the_range(self):
        one, two = m.compare(3, 60, 9, 70), m.compare(9, 70, 3, 60)
        self.assertAlmostEqual(one["low"], -two["high"])
        self.assertAlmostEqual(one["p_value"], two["p_value"])

    def test_every_small_table_is_sane(self):
        for na in range(1, 8):
            for nb in range(1, 8):
                for a in range(na + 1):
                    for b in range(nb + 1):
                        out = m.compare(a, na, b, nb)
                        self.assertTrue(0 <= out["p_value"] <= 1)
                        self.assertTrue(-1 <= out["low"] <= out["difference"] + 1e-12)
                        self.assertTrue(out["difference"] - 1e-12 <= out["high"] <= 1)

    def test_json_on_every_command(self):
        for args in (("size", "--rate", "4%", "--lift", "15%"),
                     ("verdict", "--visitors", "0", "--rate", "0", "--lift", "10%"),
                     ("split", "--a", "5", "--b", "0"),
                     ("result", "--a", "0/1", "--b", "0/1")):
            with self.subTest(args=args):
                json.loads(run(*args, "--json")[1])


class BadInput(unittest.TestCase):
    def test_exit_2_with_a_clear_line(self):
        cases = [
            "size --rate 6 --lift 10%", "size --rate 6% --lift 10", "size --rate 0 --lift 10%",
            "size --rate 100% --lift 10%", "size --rate 60% --lift 90%", "size --rate 6% --lift 0%",
            "size --rate nan --lift 10%", "size --rate 1e-3 --lift 10%", "size --rate 6% --drop 150%",
            "size --rate 6% --lift 10% --visitors 0", "size --rate 6% --lift 10% --alpha 0",
            "size --rate 6% --lift 10% --power 100%", "size --rate 6%", "size --rate ٦% --lift 10%",
            "verdict --visitors 14.5 --rate 6% --lift 10%", "verdict --visitors 1,40 --rate 6% --lift 10%",
            "verdict --visitors 1400 --rate 6% --lift 10% --max-weeks 1",
            "verdict --visitors 1400 --rate 6% --lift 10% --max-weeks 9999",
            "verdict --visitors 1400 --rate 6% --lift 10% --watch-weeks 0",
            "verdict --visitors 99999999999 --rate 6% --lift 10%",
            "split --a 0 --b 0", "split --a x --b 5", "split --a 5 --b 5 --share 100%",
            "split --a 5 --b 5 --share 0", "result --a 5/3 --b 1/2", "result --a 0/0 --b 1/2",
            "result --a 5 --b 1/2", "result --a 1/2/3 --b 1/2", "result --a 1/2 --b 1/2 --planned 0",
            "result --a 1/2 --b 1/2 --planned 9 --before-after", "nonsense", "",
        ]
        for line in cases:
            code, out, err = run(*line.split())
            with self.subTest(line=line):
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertTrue(err.strip())
                self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
