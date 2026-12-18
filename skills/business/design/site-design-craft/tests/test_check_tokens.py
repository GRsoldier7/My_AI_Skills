import copy, json, re, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_tokens import check, contrast, fluid, parse

GOOD = json.loads((ROOT / "assets/tokens.example.json").read_text())


class Tokens(unittest.TestCase):
    def setUp(self):
        self.t = copy.deepcopy(GOOD)

    def fails(self):
        return " | ".join(check(self.t)[0])

    def looks(self):
        return " | ".join(check(self.t)[1])

    def test_example_is_clean(self):
        self.assertEqual(check(self.t)[:2], ([], []))

    def test_known_contrast_values(self):
        c = lambda a, b: contrast(parse(a)[0], parse(b)[0])
        self.assertAlmostEqual(c("#000", "#fff"), 21, 2)
        self.assertAlmostEqual(c("#767676", "#ffffff"), 4.54, 2)
        self.assertAlmostEqual(c("#777777", "#ffffff"), 4.48, 2)

    def test_oklch_matches_hex(self):
        # Known values: pure red is oklch(0.628 0.2577 29.23).
        for got, want in zip(parse("oklch(0.62796 0.25768 29.234)")[0], (1, 0, 0)):
            self.assertAlmostEqual(got, want, 2)
        self.assertAlmostEqual(contrast(parse("oklch(100% 0 0)")[0], parse("#000")[0]), 21, 1)
        self.assertFalse(parse("oklch(0.7 0.4 150)")[1])

    def test_faint_text_fails_and_is_not_rounded_up(self):
        self.t["colors"].update(paper="#ffffff", **{"ink-quiet": "#777777"})
        self.assertIn("ink-quiet on paper (text): 4.47:1", self.fails())
        self.t["pairs"][1][2] = "large"
        self.assertEqual(self.fails(), "")

    def test_bad_input_is_named(self):
        self.t["colors"]["spark"] = "lime-ish"; self.assertIn("spark", self.fails())
        self.t["pairs"].append(["ink", "nowhere", "text"]); self.assertIn("no colour named nowhere", self.fails())
        self.t["pairs"].append(["ink", "paper", "body"]); self.assertIn("use is one of", self.fails())
        del self.t["type"]["item"]["max"]; self.assertIn("type item", self.fails())

    def test_no_text_pair_is_not_a_pass(self):
        self.t["pairs"] = []
        self.assertIn("contrast is not checked", self.fails())

    def test_unused_colour_close_steps_and_small_body(self):
        self.t["colors"]["extra"] = "#ff00aa"; self.t["type"]["item"]["max"] = 19; self.t["type"]["item"]["min"] = 18
        self.assertIn("extra is in no pair", self.looks()); self.assertIn("item (19px) and body (18px)", self.looks())
        self.t["type"]["body"]["min"] = 14; self.assertIn("type body: 14px", self.fails())

    def test_fluid_size_hits_both_ends(self):
        lo, rem, vw, hi = map(float, re.fullmatch(r"clamp\(([\d.]+)rem, ([-\d.]+)rem \+ ([\d.]+)vw, ([\d.]+)rem\)", fluid(40, 84)).groups())
        self.assertEqual((lo * 16, hi * 16), (40, 84))
        for width, want in ((360, 40), (1280, 84)):
            self.assertAlmostEqual(rem * 16 + vw * width / 100, want, 1)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            p, css = Path(d) / "t.json", Path(d) / "t.css"
            run = lambda: subprocess.run([sys.executable, ROOT / "scripts/check_tokens.py", p, "--css", css], capture_output=True, text=True)
            p.write_text(json.dumps(self.t)); self.assertEqual(run().returncode, 0)
            self.assertIn("--ink: #16231d;", css.read_text()); self.assertEqual(css.read_text().count("{"), 1)
            css.unlink(); self.t["colors"]["ink"] = "#f0f0f0"; p.write_text(json.dumps(self.t))
            self.assertEqual(run().returncode, 1); self.assertFalse(css.exists())
            p.write_text("[1]"); r = run(); self.assertEqual(r.returncode, 1); self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
