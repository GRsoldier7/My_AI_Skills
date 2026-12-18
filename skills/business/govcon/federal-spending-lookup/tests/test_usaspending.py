"""Offline tests. The service is replaced by made-up answers; nothing leaves the machine."""
import contextlib
import http.client
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import usaspending as u  # noqa: E402


def row(n, end="2027-03-01", amount=100.0):
    return {"internal_id": n, "Award ID": f"TEST{n}", "Recipient Name": "EXAMPLE CO", "End Date": end,
            "Award Amount": amount, "NAICS": {"code": "541512", "description": "DESIGN"}, "PSC": None,
            "generated_internal_id": f"CONT_AWD_TEST{n}_9700_-NONE-_-NONE-"}


class Run(unittest.TestCase):
    def go(self, argv, answers):
        """answers: path start -> reply, list of replies, or an exception."""
        self.sent = []

        def fake(path, body=None, tries=3, timeout=90):
            self.sent.append((path, body))
            for start, reply in answers.items():
                if path.startswith(start):
                    if isinstance(reply, list):
                        reply = reply.pop(0)
                    if isinstance(reply, Exception):
                        raise reply
                    return reply
            if path.startswith("awards/last_updated"):
                return {"last_updated": "01/02/2027"}
            raise AssertionError(f"unexpected call {path}")

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(u, "call", fake), mock.patch.object(sys, "argv", ["x"] + argv), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = u.main()
            except SystemExit as e:
                code = e.code
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def page(self, rows, more=False):
        return {"results": rows, "page_metadata": {"hasNext": more}}

    def test_search_filters_and_rows(self):
        code, got, _ = self.go(
            ["search", "--naics", "541512", "--agency", "Example Department", "--set-aside", "sdvosbc",
             "--since", "2026-01-01", "--until", "2026-06-30", "--limit", "1"],
            {"search/spending_by_award_count": {"results": {"contracts": 7}},
             "search/spending_by_award/": self.page([row(1)], True)})
        self.assertEqual(code, 0)
        self.assertEqual(got["total_awards"], 7)
        self.assertTrue(got["more_exist"])
        self.assertEqual(got["rows"][0]["NAICS"], "541512 DESIGN")
        self.assertIn("Link", got["rows"][0])
        self.assertEqual(got["data_updated"], "01/02/2027")
        f = self.sent[0][1]["filters"]
        self.assertEqual(f["set_aside_type_codes"], ["SDVOSBC"])
        self.assertEqual(f["time_period"], [{"start_date": "2026-01-01", "end_date": "2026-06-30"}])
        self.assertTrue(any("Empty in every row" in n for n in got["notes"]))

    def test_failed_count_is_unknown_not_zero(self):
        code, got, _ = self.go(["search", "--naics", "541512"], {
            "search/spending_by_award_count": u.ServiceError("slow", 4),
            "search/spending_by_award/": self.page([row(1)])})
        self.assertEqual(code, 0)
        self.assertIsNone(got["total_awards"])
        self.assertTrue(any("count did not come back" in n for n in got["notes"]))

    def test_empty_answer_warns_about_spelling(self):
        _, got, _ = self.go(["search", "--agency", "Wrong Name", "--no-count"],
                            {"search/spending_by_award/": self.page([])})
        self.assertIn("misspelled", got["notes"][0])

    def test_no_answer_is_an_error(self):
        code, got, err = self.go(["search", "--naics", "541512"],
                                 {"search/spending_by_award/": u.ServiceError("no answer", 4)})
        self.assertEqual((code, got), (4, None))
        self.assertIn("no answer", err)

    def test_expiring_window_and_stop(self):
        code, got, _ = self.go(
            ["expiring", "--naics", "541512", "--ends-from", "2027-01-01", "--ends-to", "2027-06-30"],
            {"search/spending_by_award/": [
                self.page([row(1, "2030-01-01"), row(2, "2027-06-30"), row(3, None)], True),
                self.page([row(4, "2027-01-01"), row(5, "2026-12-31")], True)]})
        self.assertEqual(code, 0)
        self.assertEqual([r["Award ID"] for r in got["rows"]], ["TEST4", "TEST2"])
        self.assertTrue(got["complete"])

    def test_expiring_says_when_incomplete(self):
        _, got, _ = self.go(
            ["expiring", "--naics", "541512", "--ends-from", "2027-01-01", "--ends-to", "2027-06-30",
             "--max-pages", "1"],
            {"search/spending_by_award/": self.page([row(1, "2030-01-01")], True)})
        self.assertFalse(got["complete"])
        self.assertTrue(any(n.startswith("INCOMPLETE") for n in got["notes"]))

    def test_award_number_with_two_owners_is_not_guessed(self):
        _, got, _ = self.go(["award", "TEST-1"], {"search/spending_by_award/": [
            self.page([row(1), row(1)]), self.page([]), self.page([])]})
        self.assertEqual(len(got["matches"]), 2)
        self.assertNotIn("award", got)

    def test_award_detail(self):
        _, got, _ = self.go(["award", "CONT_AWD_TEST1_9700_-NONE-_-NONE-"], {"awards/CONT": {
            "piid": "TEST1", "total_obligation": 5.0, "base_and_all_options": 9.0,
            "period_of_performance": {"end_date": "2027-01-01", "potential_end_date": "2029-01-01 00:00:00"},
            "latest_transaction_contract_data": {"type_set_aside": "8AN"}}})
        self.assertEqual(got["award"]["potential_end"], "2029-01-01")
        self.assertEqual((got["award"]["obligated"], got["award"]["ceiling"]), (5.0, 9.0))

    def test_wrong_input(self):
        for argv in (["search"], ["search", "--naics", "54x"], ["search", "--keyword", "it"],
                     ["search", "--naics", "54", "--since", "2027-13-01"],
                     ["search", "--naics", "54", "--since", "2027-02-01", "--until", "2027-01-01"],
                     ["search", "--naics", "54", "--limit", "0"],
                     ["expiring", "--naics", "54", "--ends-from", "2027-02-01", "--ends-to", "2027-01-01"],
                     ["history", "abc"], ["orders", "CONT_AWD_X_1_2_3"]):
            with self.subTest(argv):
                code, got, err = self.go(argv, {})
                self.assertEqual((code, got), (2, None))
                self.assertTrue(err)

    def test_trend_of_zeros_warns(self):
        zero = {"results": [{"time_period": {"fiscal_year": str(y)}, "aggregated_amount": 0} for y in (2024, 2025)]}
        _, got, _ = self.go(["trend", "--agency", "Departmnt of Nothing"], {"search/spending_over_time/": zero})
        self.assertEqual(got["rows"], [])
        self.assertIn("misspelled", got["notes"][0])

    def test_award_number_typed_another_way(self):
        hit = {**row(1), "Award ID": "AB940627P0132"}
        for typed in ("AB9406-27-P-0132", "ab940627p0132", "AB9406 27 P 0132"):
            _, got, _ = self.go(["award", typed], {"awards/CONT": {"piid": "AB940627P0132"}, "search/spending_by_award/": [
                self.page([hit]), self.page([]), self.page([])]})
            self.assertEqual(got["award"]["number"], "AB940627P0132")
            self.assertIn("AB940627P0132", self.sent[0][1]["filters"]["award_ids"])

    def test_long_id_in_small_letters(self):
        self.go(["award", "cont_awd_test1_9700_-none-_-none-"], {"awards/CONT_AWD_TEST1": {"piid": "TEST1"}})
        self.assertTrue(self.sent[0][0].startswith("awards/CONT_AWD_TEST1_9700"))

    def test_grant_number_is_found(self):
        hit = {**row(1), "Award ID": "27-087", "generated_internal_id": "ASST_NON_27-087_99"}
        _, got, _ = self.go(["award", "27-087"], {"awards/ASST": {"fain": "27-087"}, "search/spending_by_award/": [
            self.page([]), self.page([]), self.page([hit])]})
        self.assertEqual(got["award"]["number"], "27-087")

    def test_award_number_not_found_says_what_was_searched(self):
        _, got, _ = self.go(["award", "X1"], {"search/spending_by_award/": self.page([])})
        self.assertIn("Loans", got["notes"][0])

    def test_common_award_number_says_more_exist(self):
        hit = {**row(1), "Award ID": "0001"}
        _, got, _ = self.go(["award", "0001"], {"search/spending_by_award/": [
            self.page([hit], True), self.page([]), self.page([])]})
        self.assertTrue(got["more_exist"])
        self.assertNotIn("award", got)
        self.assertTrue(got["notes"][0].startswith("INCOMPLETE"))

    def test_trend_marks_part_years(self):
        years = {"results": [{"time_period": {"fiscal_year": str(y)}, "aggregated_amount": 5} for y in (2024, 2025, 2026)]}
        _, got, _ = self.go(["trend", "--naics", "54", "--since", "2024-03-01", "--until", "2025-12-31"],
                            {"search/spending_over_time/": years})
        self.assertEqual([r.get("part_of_year", False) for r in got["rows"]], [True, False, True])
        self.assertIn("2024, 2026", got["notes"][0])
        _, got, _ = self.go(["trend", "--naics", "54", "--since", "2023-10-01", "--until", "2025-09-30"],
                            {"search/spending_over_time/": years})
        self.assertFalse(any("part_of_year" in r for r in got["rows"]))

    def test_vehicles_sort_by_their_own_end_date(self):
        self.go(["search", "--type", "idvs", "--naics", "54", "--sort", "End Date", "--no-count"],
                {"search/spending_by_award/": self.page([row(1)])})
        self.assertEqual(self.sent[0][1]["sort"], "Last Date to Order")

    def test_reply_cut_off_is_no_answer(self):
        for broken in (http.client.IncompleteRead(b"{"), http.client.BadStatusLine("x"), ValueError("not text")):
            with mock.patch.object(u.urllib.request, "urlopen", side_effect=broken), mock.patch.object(u.time, "sleep"):
                with self.assertRaises(u.ServiceError) as caught:
                    u.call("x/")
            self.assertEqual(caught.exception.code, 4)


if __name__ == "__main__":
    unittest.main()
