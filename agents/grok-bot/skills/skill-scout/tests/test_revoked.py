"""Offline tests. Run: python3 -I tests/test_revoked.py   Any network call fails the run."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
NET = []


def hook(event, args):
    if event.startswith(("socket.", "urllib.", "http.", "subprocess.", "os.system")):
        NET.append(event)
        raise RuntimeError("network or process call: " + event)


sys.addaudithook(hook)
spec = importlib.util.spec_from_file_location("revoked", os.path.join(HERE, "..", "scripts", "revoked.py"))
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def entry(repo):
    return {"repo": repo, "reason": "made-up reason", "action": "made-up action", "date": "2026-12-23"}


def rows(n, *extra):  # made-up names, built at run time
    return [entry("revoked-owner-%d/bad-kit-%d" % (i, i)) for i in range(n)] + [entry(r) for r in extra]


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def file(self, content, name="list.json"):
        path = os.path.join(self.tmp.name, name)
        with open(path, "wb") as f:
            f.write(content if isinstance(content, bytes) else json.dumps(content).encode())
        return path

    def run_it(self, content, *args, small=True):
        path = content if isinstance(content, str) else self.file(content)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rc.main(["--list", path] + (["--min-entries", "1"] if small else []) + list(args))
        return code, out.getvalue(), err.getvalue()

    def stopped(self, content, small=True):
        code, out, err = self.run_it(content, "good/repo", small=small)
        self.assertEqual((code, out), (3, ""))
        self.assertIn("Do not download", err)
        return err

    def test_clean(self):
        code, out, _ = self.run_it({"revoked": rows(350)}, "good/repo", "other/repo", small=False)
        self.assertEqual(code, 0)
        self.assertIn("2 names, 0 revoked, 0 not checked; list: 350", out)

    def test_revoked_is_caught(self):
        code, out, _ = self.run_it({"revoked": rows(350)}, "good/repo", "revoked-owner-7/bad-kit-7", small=False)
        self.assertEqual(code, 1)
        self.assertIn("REVOKED revoked-owner-7/bad-kit-7 | 2026-12-23 | made-up reason | made-up action", out)

    def test_every_spelling_is_caught(self):
        for s in ("BAD/Kit.Js", " bad/kit.js ", "https://github.com/bad/kit.js", "http://www.GitHub.com/Bad/Kit.js/",
                  "https://github.com/bad/kit.js.git", "git" + "@github.com:bad/kit.js.git", "ssh://git" + "@github.com/bad/kit.js",
                  "git+https://github.com/bad/kit.js", "github.com/bad/kit.js/tree/main/skills/x", "bad/kit.js/some-skill",
                  "https://github.com/bad/kit.js?tab=readme#top"):
            with self.subTest(s):
                self.assertEqual(self.run_it({"revoked": rows(0, "Bad/Kit.JS")}, s)[0], 1)

    def test_near_names_pass(self):
        for s in ("bad/kit2", "bad/ki", "bad2/kit", "kit/bad", "bad/kit.js"):
            with self.subTest(s):
                self.assertEqual(self.run_it({"revoked": rows(0, "bad/kit")}, s)[0], 0)

    def test_double_entries(self):
        code, out, _ = self.run_it({"revoked": rows(0, "bad/kit", "BAD/Kit", "https://github.com/bad/kit")}, "Bad/kit", "bad/KIT")
        self.assertEqual(code, 1)
        self.assertIn("2 names, 2 revoked, 0 not checked; list: 1 repositories, 2 double entries", out)

    def test_double_entries_do_not_hide_a_short_list(self):
        self.assertIn("expected at least 350", self.stopped({"revoked": rows(349, "Revoked-Owner-1/bad-kit-1")}, small=False))

    def test_bad_lists_stop(self):
        whole = json.dumps({"revoked": rows(3)}).encode()
        cases = {"empty file": b"", "no json": b"<html>404</html>", "cut off": whole[:-20], "not utf-8": b"\xff\xfe\x00",
                 "null": b"null", "bare list": rows(3), "no key": {"other": []}, "empty list": {"revoked": []},
                 "wrong type": {"revoked": {"repo": "a/b"}}, "entry no block": {"revoked": ["a/b"]},
                 "entry no repo": {"revoked": rows(2) + [{"reason": "x"}]}, "entry bad repo": {"revoked": rows(2, "no-slash")},
                 "entry number": {"revoked": rows(2, 5)}, "same key twice": b'{"revoked": [{"repo": "a/b"}], "revoked": [{"repo": "c/d"}]}',
                 "deep": b"[" * 200000}
        for name, content in cases.items():
            with self.subTest(name):
                self.stopped(content)

    def test_missing_list_stops(self):
        self.stopped(os.path.join(self.tmp.name, "not-there.json"))

    def test_short_list_stops_by_default(self):
        self.stopped({"revoked": rows(349)}, small=False)

    def test_unreadable_names_are_not_clean(self):
        for s in ("justaname", "https://gitlab.com/bad/kit", "git" + "@gitlab.com:bad/kit", "b\u0430d/kit", "a/b/c/d", "../x", "a/..", ""):
            with self.subTest(s):
                code, out, _ = self.run_it({"revoked": rows(1)}, "good/repo", s)
                self.assertEqual(code, 2)
                self.assertIn("NOT CHECKED", out)

    def test_hit_wins_over_unreadable(self):
        code, out, _ = self.run_it({"revoked": rows(0, "bad/kit")}, "justaname", "bad/kit")
        self.assertEqual(code, 1)
        self.assertIn("NOT CHECKED justaname", out)

    def test_names_file(self):
        names = self.file(b"# comment\n\ngood/repo\r\nBAD/kit\n", "names.txt")
        self.assertEqual(self.run_it({"revoked": rows(0, "bad/kit")}, "--repos", names)[0], 1)
        for bad in (self.file(b"", "none.txt"), os.path.join(self.tmp.name, "gone.txt"), self.file(b"\xff\xfe", "odd.txt")):
            self.assertEqual(self.run_it({"revoked": rows(1)}, "--repos", bad)[0], 2)

    def test_no_control_signs_in_output(self):
        bad = dict(entry("bad/kit"), reason="x\x1b[2Jy\nREVOKED z")
        out = self.run_it({"revoked": [bad]}, "bad/kit")[1]
        self.assertNotIn("\x1b", out)
        self.assertEqual(len(out.splitlines()), 2)

    def test_zz_no_network(self):
        self.assertEqual(NET, [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
