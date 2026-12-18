"""Faults found in the last review, one test each. All files are made up."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_office import Base, run  # noqa: E402


class Sheets(Base):
    def book(self, name="in.xlsx", extra=None):
        from openpyxl import Workbook
        from openpyxl.worksheet.table import Table
        wb = Workbook()
        ws = wb.active
        ws.title = "List"
        for row in (["Item", "Qty", "Price"], ["a", 1, 10], ["b", 2, 20]):
            ws.append(row)
        ws.add_table(Table(displayName="Sales", ref="A1:C3"))
        other = wb.create_sheet("Sum")
        other["A1"] = "=SUM(List!B2:B3)"
        if extra:
            extra(wb)
        wb.save(self.d / name)
        return self.d / name

    def open(self, name="out.xlsx"):
        from openpyxl import load_workbook
        return load_workbook(self.d / name)

    def edit(self, book, *args):
        return run("xlsx_edit.py", book, *args, "--out", self.d / "out.xlsx")

    def test_rename_only_changes_capitals(self):
        code, out = self.edit(self.book(), "--rename-sheet", "List:LIST")
        self.assertEqual(code, 0, out)
        wb = self.open()
        self.assertEqual(wb.sheetnames, ["LIST", "Sum"])
        self.assertEqual(wb["Sum"]["A1"].value, "=SUM(LIST!B2:B3)")

    def test_name_that_lost_its_letters_is_refused(self):
        book = self.book()
        for bad in ("Rates='List'!:", "Rates=List!2", "Rates=", "Rates=Nope!$A$1", "Rates=A1:B2",
                    "my rates=List!$A$1", "AB12=List!$A$1", "Rates=List!B", "Rates=SUM(List!:)"):
            with self.subTest(bad):
                self.assertNotEqual(self.edit(book, "--define-name", bad)[0], 0)
                self.assertFalse((self.d / "out.xlsx").exists())
        for good in ("Rates='List'!$B$2:$B$3", "Rates==List!$B:$B", "Rates=List!$1:$2", "Rates=0.07",
                     "Rates=List!$A$1,Sum!$A$1", "Rates=Sales[Qty]", 'Rates="x"',
                     "Rates=OFFSET(List!$A$1,0,0,COUNTA(List!$A:$A),1)"):
            with self.subTest(good):
                code, out = self.edit(book, "--define-name", good, "--overwrite")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.open().defined_names["Rates"].attr_text,
                                 good.split("=", 1)[1].removeprefix("="))

    def test_formula_that_lost_its_letters_is_refused(self):
        book = self.book()
        for bad in ("E2==SUM(:)", "E2==List!", "E2==SUM(List!:)*2"):
            with self.subTest(bad):
                self.assertNotEqual(self.edit(book, "--set", bad)[0], 0)
        for good in ("E2==SUM($B$2:$B$3)", "E2==SUM(Sales[[#Data],[Qty]:[Price]])", 'E2=="a: b!"',
                     "E2==IF(A2=#N/A,#REF!,1)", "E2==SUM(B2:INDEX(B:B,3))", "E2=='List'!B2",
                     "E2=='Go! now'!B2"):
            with self.subTest(good):
                code, out = self.edit(book, "--set", good, "--overwrite")
                self.assertEqual(code, 0, out)

    def test_table_heading_and_column_stay_the_same(self):
        book = self.book()
        for text in ("Quantity", "2026", "QTY"):
            with self.subTest(text):
                code, out = self.edit(book, "--sheet", "List", "--set", f"B1={text}", "--overwrite")
                self.assertEqual(code, 0, out)
                ws = self.open()["List"]
                self.assertEqual((ws["B1"].value, ws.tables["Sales"].tableColumns[1].name), (text, text))
        for bad in ("B1=", "B1=price", "B1==A2"):
            with self.subTest(bad):
                self.assertNotEqual(self.edit(book, "--sheet", "List", "--set", bad, "--overwrite")[0], 0)

    def test_heading_in_use_is_not_renamed(self):
        def used(wb):
            wb["Sum"]["A2"] = "=SUM(Sales[Qty])"
        code, out = self.edit(self.book(extra=used), "--sheet", "List", "--set", "B1=Quantity")
        self.assertEqual(code, 3, out)
        self.assertFalse((self.d / "out.xlsx").exists())

    def test_deleted_table_column_in_a_name_or_rule(self):
        from openpyxl.workbook.defined_name import DefinedName

        def named(wb):
            wb.defined_names["Amounts"] = DefinedName("Amounts", attr_text="Sales[Price]")

        def other_table(wb):
            from openpyxl.worksheet.table import Table
            ws = wb.create_sheet("Two")
            for row in (["Price", "x"], [1, 2]):
                ws.append(row)
            ws.add_table(Table(displayName="Costs", ref="A1:B2"))
            ws["D1"] = "=SUM(Costs[Price])"
        for extra, want in ((named, 3), (other_table, 0)):
            with self.subTest(extra.__name__):
                code, out = run("xlsx_restructure.py", self.book(extra=extra), "--sheet", "List",
                                "--delete-cols", "C", "--out", self.d / "r.xlsx")
                self.assertEqual(code, want, out)

    def test_half_a_formula_is_refused_and_a_whole_one_is_not(self):
        book = self.book()
        for bad in ("E2==B2*", "E2==+", "E2==B2**2", "E2==SUM(B2,/2)", "E2==IF(B2=,1,2)"):
            with self.subTest(bad):
                self.assertNotEqual(self.edit(book, "--sheet", "List", "--set", bad)[0], 0)
                self.assertFalse((self.d / "out.xlsx").exists())
        for good in ("=SUM(B2: B3)", "=B2*$C$2", "=-B2--C2", '=B2&"x"', '="x"&B2', "=B2<>-1",
                     "=IF(B2>=2,,-1)", "=50%*B2", "=SUM({1,-2;3,4})", "=SUM(B:B)", "=(B2)^-1",
                     "=SUM('Sum'!A1 : A2)", "=Sales[[#All],[Qty]]"):
            with self.subTest(good):
                code, out = self.edit(book, "--sheet", "List", "--set", f"E2={good}", "--overwrite")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.open()["List"]["E2"].value, good)

    def test_names_that_end_in_a_function_or_do_sums(self):
        def rate(wb):
            from openpyxl.workbook.defined_name import DefinedName
            wb.defined_names["Rate"] = DefinedName("Rate", attr_text="List!$B$2")
        book = self.book(extra=rate)
        for good in ("N=List!$B$2:INDEX(List!$B:$B,COUNTA(List!$B:$B))", "N=List!$A$1:List!$B$2",
                     "N=Rate*2", "N=2*3", "N=List!$B$2:'List'!$B$3"):
            with self.subTest(good):
                code, out = self.edit(book, "--define-name", good, "--overwrite")
                self.assertEqual(code, 0, out)
        for bad in ("N=Rate*", "N=Rat*2", "N=$B$2*2", "N=List!$B$2:", "N=List!$B$2:B"):
            with self.subTest(bad):
                self.assertNotEqual(self.edit(book, "--define-name", bad, "--overwrite")[0], 0)

    def test_removing_a_whole_table_that_is_still_used(self):
        for used, want in (("=SUM(Sales[Qty])", 3), ("=ROWS(sales)", 3), ('="Sales"', 0),
                           ("=Sales!A1", 0), (None, 0)):
            def extra(wb, used=used):
                wb.create_sheet("Sales")
                wb["List"]["A9"] = "stays"
                wb["List"]["D2"] = "=SUM(Sales[Qty])"       # goes with the table
                wb["Sum"]["A1"] = used
            with self.subTest(used):
                out_file = self.d / "r.xlsx"
                out_file.unlink(missing_ok=True)
                code, out = run("xlsx_restructure.py", self.book(extra=extra), "--sheet", "List",
                                "--delete-rows", "1:3", "--out", out_file)
                self.assertEqual((code, out_file.exists()), (want, want == 0), out)

    def test_copy_keeps_page_look(self):
        def look(wb):
            ws = wb["List"]
            ws.oddFooter.center.text = "Page &P"
            ws.sheet_view.showGridLines = False
            ws.print_area = ["A1:B2", "C1:C3"]
            ws.print_title_rows = "1:1"
        code, out = self.edit(self.book(extra=look), "--copy-sheet", "List:Twin")
        self.assertEqual(code, 0, out)
        ws = self.open()["Twin"]
        self.assertEqual(ws.oddFooter.center.text, "Page &P")
        self.assertFalse(ws.sheet_view.showGridLines)
        self.assertEqual(ws.print_area, "'Twin'!$A$1:$B$2,'Twin'!$C$1:$C$3")
        self.assertEqual(ws.print_title_rows, "$1:$1")

    def test_short_table_row_is_reported(self):
        code, out = self.edit(self.book(), "--sheet", "List", "--table-append", 'Sales=["c", 3]')
        self.assertEqual(code, 0, out)
        self.assertIn("Price", str(out["warnings"]))


class Slides(Base):
    def test_chart_with_too_few_values(self):
        plan = {"slides": [{"layout": "title_only", "title": "T", "charts": [
            {"type": "bar", "categories": ["Q1", "Q2"], "series": {"North": [1]}}]}]}
        self.assertNotEqual(run("pptx_create.py", self.js("p.json", plan), self.d / "a.pptx")[0], 0)
        plan["slides"][0]["charts"][0]["series"]["North"] = [1, None]
        code, out = run("pptx_create.py", self.js("p.json", plan), self.d / "a.pptx")
        self.assertEqual(code, 0, out)
        for spec, want in (({"categories": ["a", "b"], "series": {"North": [1]}}, False),
                           ({"ops": [{"op": "update_series", "name": "North", "values": [5]}]}, False),
                           ({"ops": [{"op": "update_series", "name": "North", "values": [5, 6]}]}, True)):
            with self.subTest(spec):
                code, out = run("pptx_edit.py", self.d / "a.pptx", "--chart-data",
                                self.js("c.json", spec), "--output", self.d / "b.pptx")
                self.assertEqual((code == 0, (self.d / "b.pptx").exists()), (want, want), out)

    def test_notes_page_without_a_text_box(self):
        from pptx import Presentation
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = "old words"
        frame = slide.notes_slide.notes_placeholder._element
        frame.getparent().remove(frame)
        prs.save(self.d / "n.pptx")
        code, out = run("pptx_edit.py", self.d / "n.pptx", "--replace-text", "old", "new",
                        "--output", self.d / "m.pptx")
        self.assertEqual(code, 0, out)
        self.assertEqual(run("pptx_read.py", self.d / "m.pptx", "--notes")[0], 0)
        self.assertNotEqual(run("pptx_edit.py", self.d / "n.pptx", "--set-notes", "0", "x",
                                "--output", self.d / "k.pptx")[0], 0)


if __name__ == "__main__":
    unittest.main()
