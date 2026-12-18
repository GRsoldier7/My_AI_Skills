"""Tests for check_plan.py and for the template people copy."""
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_plan as c  # noqa: E402

GOOD = {"event": "generate_lead", "kind": "lead", "fires_on": "server_success",
        "parameters": "form_name=contact", "owner": "Site builder",
        "decision": "Keep or undo the new page", "check": "Enquiry inbox"}


def findings(ga4=False, **changes):
    return c.check_rows([("line 2", {**GOOD, **changes})], ga4)


def problems(ga4=False, **changes):
    return [f["text"] for f in findings(ga4, **changes) if f["level"] == "problem"]


def run_file(content, name="plan.csv", *flags):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = c.main([str(path), *flags])
        return code, out.getvalue(), err.getvalue()


def template():
    text = (ROOT / "references" / "tracking-plan.md").read_text(encoding="utf-8")
    return re.search(r"```csv\n(.*?)```", text, re.S).group(1)


class Proof6(unittest.TestCase):
    def test_illegal_names(self):
        for name in ("Generate Lead", "2nd_lead", "lead-sent", "_lead", "lead!", "GenerateLead", "", "leadé"):
            with self.subTest(name=name):
                self.assertTrue(problems(event=name))

    def test_personal_data(self):
        for name in ("email", "userEmail", "email_hash", "phone_number", "first_name", "customer_name",
                     "name", "message", "home_address", "ip_address", "zip", "dob", "Phone", "card_number"):
            with self.subTest(name=name):
                self.assertTrue(any("personal" in p for p in problems(parameters=name)))
        for value in ("ref=jo@example.com", "page=/thanks?e=jo%40example.com", "ref=+1 (555) 010-0199",
                      "ref=555-010-0199", "ref=192.0.2.10", "ref=000-12-3456"):
            with self.subTest(value=value):
                self.assertTrue(any("looks like" in p for p in problems(parameters=value)))

    def test_personal_example_is_not_repeated(self):
        self.assertNotIn("jo@example.com", json.dumps(findings(parameters="ref=jo@example.com")))

    def test_lead_on_a_button_press(self):
        for kind in ("lead", "sale"):
            for trigger in ("click", "form_submit", "page_view"):
                with self.subTest(kind=kind, trigger=trigger):
                    self.assertTrue(any("server" in p for p in problems(kind=kind, fires_on=trigger)))

    def test_lead_disguised_as_a_step(self):
        self.assertTrue(problems(kind="step", fires_on="click"))
        self.assertFalse(problems(kind="step", fires_on="click", event="lead_form_click"))


class Rules(unittest.TestCase):
    def test_good_row_is_clean(self):
        self.assertEqual(findings(), [])
        self.assertEqual(findings(ga4=True), [])

    def test_harmless_parameters_pass(self):
        fine = ("form_name; page_name; item_name; campaign_name; error_type; device=mobile; "
                "contact_method=phone; order=2026-000123; version=1.2.3; smartphone; shipping_tier")
        self.assertEqual(problems(parameters=fine), [])

    def test_owner_and_decision(self):
        for empty in ("", "  ", "TBD", "n/a", "?", None):
            with self.subTest(empty=empty):
                self.assertTrue(problems(owner=empty))
                self.assertTrue(problems(decision=empty))

    def test_duplicates(self):
        rows = [("line 2", GOOD), ("line 3", {**GOOD, "event": "Generate_Lead"}),
                ("line 4", {**GOOD, "event": "lead_generate"})]
        found = c.check_rows(rows)
        self.assertTrue(any(f["where"] == "line 3" and "Duplicate of line 2" in f["text"] for f in found))
        self.assertTrue(any(f["where"] == "line 4" and f["level"] == "warning" for f in found))
        self.assertTrue(problems(parameters="a; A"))

    def test_sale_warnings(self):
        texts = " ".join(f["text"] for f in findings(kind="sale", parameters="value=5"))
        self.assertIn("transaction_id", texts)
        self.assertIn("currency", texts)

    def test_ga4_only_on_request(self):
        for change in ({"event": "lead_" + "x" * 40}, {"event": "form_submit", "kind": "step"},
                       {"event": "query_id_x"}, {"parameters": "ga_source"},
                       {"parameters": "p" * 41}, {"parameters": "plan=" + "x" * 101},
                       {"parameters": "; ".join(f"p{i}" for i in range(26))}):
            with self.subTest(change=change):
                self.assertEqual(problems(**change), [])
                self.assertTrue(any(p.startswith("GA4") for p in problems(ga4=True, **change)))

    def test_ga4_edges_pass(self):
        self.assertEqual(problems(ga4=True, event="x" * 40, parameters="; ".join(
            ["p" * 40, "page_location=" + "x" * 1000] + [f"p{i}" for i in range(23)])), [])


class Files(unittest.TestCase):
    def test_template_passes(self):
        for flags in ((), ("--ga4",)):
            code, out, _ = run_file(template(), "plan.csv", *flags)
            self.assertEqual(code, 0, out)
            self.assertIn("Problems: 0. Warnings: 0.", out)

    def test_json_forms(self):
        for data in ([GOOD], {"events": [GOOD]}, [{**GOOD, "parameters": ["form_name"]}],
                     [{**GOOD, "parameters": {"form_name": "contact", "value": 5, "currency": "USD"}}]):
            self.assertEqual(run_file(json.dumps(data), "plan.json")[0], 0)

    def test_json_output(self):
        code, out, _ = run_file(template().replace("server_success", "click"), "plan.csv", "--json")
        self.assertEqual((code, json.loads(out)["passed"]), (1, False))

    def test_excel_marks_and_header_case(self):
        text = "﻿" + template().replace("fires_on", "Fires On", 1).replace("\n", "\r\n")
        self.assertEqual(run_file(text)[0], 0)

    def test_unreadable_files_exit_2(self):
        head = "event,kind,fires_on,parameters,owner,decision\n"
        cases = {
            "empty": ("", "p.csv"), "blank": ("\n , \n", "p.csv"), "header only": (head, "p.csv"),
            "missing column": ("event,kind\na,lead\n", "p.csv"),
            "twice": (head.replace("kind", "event"), "p.csv"),
            "extra cell": (head + "a,lead,click,,x,one, two\n", "p.csv"),
            "short row": (head + "a,lead\n", "p.csv"),
            "open quote": (head + '"a,lead,click,,x,y\n', "p.csv"),
            "not utf-8": (b"\xff\xfe\x00e", "p.csv"), "wrong type": (head, "p.txt"),
            "bad json": ("{", "p.json"), "json text": ('"x"', "p.json"), "json null": ("null", "p.json"),
            "json rows": ("[1]", "p.json"), "json none": ("[]", "p.json"),
            "json event": ('[{"event": 5}]', "p.json"), "deep": ("[" * 200000, "p.json"),
        }
        for label, (content, name) in cases.items():
            code, out, err = run_file(content, name)
            with self.subTest(label=label):
                self.assertEqual((code, out), (2, ""))
                self.assertIn("Cannot read the plan", err)

    def test_missing_file_and_folder(self):
        with tempfile.TemporaryDirectory(suffix=".csv") as folder:
            for path in (folder, folder + "/none.csv"):
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(c.main([path]), 2)

    def test_odd_parameter_shapes_do_not_crash(self):
        for value in (5, [1], True, [["a"]]):
            self.assertTrue(problems(parameters=value))

    def test_control_characters_are_not_printed(self):
        self.assertNotIn("\x1b", json.dumps(findings(event="a\x1b[31m")).encode().decode("unicode_escape"))


if __name__ == "__main__":
    unittest.main()
