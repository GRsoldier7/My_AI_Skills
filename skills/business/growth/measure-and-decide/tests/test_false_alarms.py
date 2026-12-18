"""Simulations with no real difference. Seeded, so the numbers never change."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ab_math as m  # noqa: E402


def false_alarms(looks, runs, per_look, rate, seed):
    rng = random.Random(seed)
    alarms = 0
    for _ in range(runs):
        a = b = 0
        for look in range(1, looks + 1):
            a += rng.binomialvariate(per_look, rate)
            b += rng.binomialvariate(per_look, rate)
            n = look * per_look
            if m.compare(a, n, b, n)["reading"] != "no clear difference":
                alarms += 1
                break
    return alarms / runs


class FalseAlarms(unittest.TestCase):
    def test_5_one_look_gives_about_five_percent(self):
        share = false_alarms(1, 30000, 5000, .06, seed=20261216)
        self.assertTrue(.045 <= share <= .055, share)

    def test_five_looks_give_about_fourteen_percent(self):
        share = false_alarms(5, 15000, 1000, .06, seed=20261216)
        self.assertTrue(.13 <= share <= .155, share)

    def test_small_counts_do_not_raise_the_alarm_rate(self):
        share = false_alarms(1, 15000, 60, .05, seed=20261216)
        self.assertLessEqual(share, .055, share)

    def test_planned_size_finds_a_real_lift_four_times_in_five(self):
        rng, n = random.Random(7), m.sample_size(.04, .15)
        found = sum(m.compare(rng.binomialvariate(n, .04), n, rng.binomialvariate(n, .046), n)["reading"]
                    == "B is higher" for _ in range(10000)) / 10000
        self.assertTrue(.785 <= found <= .815, found)

    def test_undo_trigger_rarely_fires_by_chance(self):
        rng, runs = random.Random(11), 8000
        for visitors, rate in ((5600, .06), (800, .02), (400, .30)):
            fired = 0
            for _ in range(runs):
                limit = m.undo_count(rng.binomialvariate(visitors, rate))
                fired += limit is not None and rng.binomialvariate(visitors, rate) <= limit
            with self.subTest(visitors=visitors, rate=rate):
                self.assertLessEqual(fired / runs, .055)

    def test_ten_percent_rule_is_noise(self):
        rng, runs = random.Random(3), 20000
        fired = 0
        for _ in range(runs):
            before, after = rng.binomialvariate(1400, .06), rng.binomialvariate(1400, .06)
            fired += after <= before * .9
        self.assertTrue(.22 <= fired / runs <= .26, fired / runs)


if __name__ == "__main__":
    unittest.main()
