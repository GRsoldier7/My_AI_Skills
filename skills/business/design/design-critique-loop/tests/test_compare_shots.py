import json, random, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_shots import compare


class CompareShots(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name); self.a, self.b, self.out = self.d / "a", self.d / "b", self.d / "pairs"
        self.a.mkdir(), self.b.mkdir()

    def shot(self, folder, name, colour="white", size=(300, 200), patch=None):
        im = Image.new("RGB", size, colour)
        if patch: im.paste("red", patch)
        im.save(folder / f"{name}.png")

    def states(self, **kw):
        return {n: s for n, s, _ in compare(self.a, self.b, self.out, **kw)}

    def test_same_picture_is_no_change_and_makes_no_pair(self):
        self.shot(self.a, "x"), self.shot(self.b, "x")
        self.assertEqual(self.states(), {"x": "NO CHANGE"}); self.assertFalse(self.out.exists())

    def test_change_is_found_and_located(self):
        self.shot(self.a, "x"), self.shot(self.b, "x", patch=(10, 20, 60, 70))
        (name, state, note), = compare(self.a, self.b, self.out)
        self.assertEqual(state, "CHANGED"); self.assertIn("x 10 to 60, y 20 to 70", note)
        self.assertEqual(Image.open(self.out / "x.png").size, (624, 228))

    def test_wide_pair_is_stacked(self):
        self.shot(self.a, "x", size=(1440, 100)), self.shot(self.b, "x", "black", (1440, 100)); self.states()
        self.assertEqual(Image.open(self.out / "x.png").size, (1440, 256))

    def test_small_change_still_counts(self):
        self.shot(self.a, "x", size=(1440, 900)), self.shot(self.b, "x", size=(1440, 900), patch=(0, 0, 14, 14))
        self.assertEqual(self.states()["x"], "CHANGED")

    def test_missing_damaged_and_resized_are_unverified(self):
        self.shot(self.a, "gone"), self.shot(self.a, "bad"), (self.b / "bad.png").write_bytes(b"not a picture")
        self.shot(self.a, "size"), self.shot(self.b, "size", size=(300, 210))
        self.assertEqual(self.states(expect=["never-taken"]), dict.fromkeys(["gone", "bad", "size", "never-taken"], "UNVERIFIED"))

    def test_blind_key_is_right(self):
        for i in range(12): self.shot(self.a, f"s{i}", "white"), self.shot(self.b, f"s{i}", "black")
        compare(self.a, self.b, self.out, blind=self.d / "key.json", rng=random.Random(3))
        key = json.loads((self.d / "key.json").read_text())["the_new_version_is"]
        self.assertEqual(set(key.values()), {"A", "B"})
        for n, side in key.items():
            sheet = Image.open(self.out / f"{n}.png"); dark = "A" if sheet.getpixel((150, 120)) == (0, 0, 0) else "B"
            self.assertEqual(side, dark)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, ROOT / "scripts/compare_shots.py", *map(str, args)], capture_output=True, text=True)

    def test_command_line(self):
        r = self.run_cli(self.a, self.b, "--out", self.out); self.assertEqual(r.returncode, 1); self.assertIn("UNVERIFIED", r.stdout)
        self.shot(self.a, "x"), self.shot(self.b, "x")
        self.assertEqual(self.run_cli(self.a, self.b, "--out", self.out).returncode, 0)
        self.assertEqual(self.run_cli(self.a, self.b, "--out", self.out, "--blind", self.out / "key.json").returncode, 2)


if __name__ == "__main__":
    unittest.main()
