"""Offline tests: python3 -I test_safety.py   (add --live for real FDA calls)"""
import contextlib, importlib.util, io, pathlib, sys, unittest
from unittest import mock
S = importlib.util.spec_from_file_location("safety", pathlib.Path(__file__).with_name("safety.py"))
safety = importlib.util.module_from_spec(S); S.loader.exec_module(safety)


def run(*a):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        code = safety.main(list(a))
    return code, b.getvalue()


class T(unittest.TestCase):
    def test_personal_input_is_refused_before_sending(self):
        with mock.patch.object(safety, "fetch", side_effect=AssertionError("sent")):
            for w in ("my lisinopril", "lisinopril 10 mg", "call 615-555-0100", "born 1/2/1980", "a@b.com", "one two three four five six seven eight nine", 'x" OR *'):
                code, out = run("recall", w)
                self.assertEqual(code, 2, w); self.assertIn("REFUSED", out)

    def test_no_match_never_reads_as_safe(self):
        with mock.patch.object(safety, "fetch", return_value=None):
            code, out = run("recall", "nosuchthing")
            self.assertEqual(code, 0); self.assertIn("NOT proof", out)
            self.assertIn("proves nothing", run("reports", "nosuchthing")[1])

    def test_one_failed_source_is_named_and_fails(self):
        def f(path, q):
            if path.startswith("food"): raise safety.LookupFailed("the service answered 500")
            return None
        with mock.patch.object(safety, "fetch", side_effect=f):
            code, out = run("recall", "thing")
            self.assertEqual(code, 1); self.assertIn("food recalls: NOT CHECKED", out)

    def test_record_is_printed_with_date_class_and_number(self):
        rec = {"meta": {"last_updated": "2026-01-01", "results": {"total": 1}}, "results": [{"recall_initiation_date": "20180412", "classification": "Class I", "status": "Ongoing", "product_description": "Thing\none", "reason_for_recall": "undeclared drug", "recall_number": "D-1"}]}
        with mock.patch.object(safety, "fetch", return_value=rec):
            out = run("recall", "thing", "--kind", "drug")[1]
            for x in ("2018-04-12", "Class I", "Thing one", "D-1", "up to 2026-01-01"): self.assertIn(x, out)

    def test_all_words_must_match(self):
        self.assertEqual(safety.query("f", "blood pressure"), 'f:"blood" AND f:"pressure"')


class Live(unittest.TestCase):
    def test_live(self):
        self.assertIn("undeclared", run("recall", "rhino", "--kind", "drug")[1])
        self.assertEqual(run("recall", "blood pressure monitor", "--kind", "device")[0], 0)
        self.assertEqual(run("shortage", "lisinopril")[0], 0)
        self.assertIn("not proof of cause", run("reports", "hydroxycut")[1])


if __name__ == "__main__":
    live = "--live" in sys.argv
    if live: sys.argv.remove("--live")
    else: del Live
    unittest.main()
