"""Faults found in the third review: each lost or changed data and still said ok."""
import pathlib
import re
import sys
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_hidden_places as hidden  # noqa: E402
from test_office import Base, run  # noqa: E402


BY, r = hidden.BY, hidden.r


class Word(Base):
    doc, body = hidden.Word.doc, hidden.Word.body

    def test_shorter_name_is_still_reported(self):
        a = self.doc(f'<w:p>{r("Acme Corp")}<w:del w:id="1" {BY}><w:r><w:delText>Acme Corp'
                     f'</w:delText></w:r></w:del></w:p>')
        code, out = run("docx_edit.py", "replace", a, "--find", "Acme Corp", "--replace", "Acme",
                        "-o", self.d / "b.docx")
        self.assertEqual(code, 3, out)
        self.assertTrue(out["still_there"])

    def test_tokens_with_spaces_and_accents(self):
        a = self.doc(f'<w:p>{r("{{Client Name}} {{prénom}} {{ ok }}")}</w:p>')
        code, out = run("docx_template.py", a, self.js("v.json", {"ok": "yes"}),
                        self.d / "b.docx", "--strict")
        self.assertEqual((code, out["unfilled_tokens"]), (1, ["Client Name", "prénom"]))
        self.assertFalse((self.d / "b.docx").exists())
        out = self.ok("docx_template.py", a, self.js("v.json", {
            "ok": "yes", "Client Name": "Ada", "prénom": "Zoé"}), self.d / "c.docx", "--strict")
        self.assertIn("Ada Zoé yes", str(self.body(self.d / "c.docx")))

    def test_comment_keeps_tabs_and_breaks_in_place(self):
        from docx import Document
        a = self.doc('<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>Price</w:t><w:tab/><w:t>ten dollars'
                     '</w:t><w:br/><w:t>per month</w:t></w:r></w:p>')
        self.ok("docx_comments.py", "add", a, "--target", "dollars", "--text", "check", "--author", "Ann",
                "-o", self.d / "b.docx")
        para = Document(self.d / "b.docx").paragraphs[0]
        self.assertEqual(para.text, "Price\tten dollars\nper month")
        self.assertTrue(all(run_.bold for run_ in para.runs if run_.text))

    def test_normalize_keeps_every_word(self):
        from docx import Document
        a = self.doc("<w:p><w:r><w:t>one </w:t></w:r><w:r><w:t>two </w:t><w:t>three</w:t></w:r></w:p>")
        self.ok("docx_edit.py", "normalize", a, "-o", self.d / "b.docx")
        self.assertEqual(Document(self.d / "b.docx").paragraphs[0].text, "one two three")

    def test_section_end_is_not_deleted(self):
        a = self.doc(f'<w:p><w:pPr><w:sectPr><w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>'
                     f'</w:sectPr></w:pPr>{r("end")}</w:p>')
        code, _ = run("docx_edit.py", "delete", a, "--index", "0", "-o", self.d / "b.docx")
        self.assertEqual(code, 3)
        self.assertFalse((self.d / "b.docx").exists())

    def test_rejected_table_goes_away(self):
        from docx import Document
        a = self.doc(f'<w:tbl><w:tblPr/><w:tblGrid><w:gridCol/></w:tblGrid><w:tr><w:trPr>'
                     f'<w:ins w:id="5" {BY}/></w:trPr><w:tc><w:p>{r("cell")}</w:p></w:tc></w:tr>'
                     f'</w:tbl>', f'<w:p>{r("after")}</w:p>')
        self.ok("docx_revisions.py", "reject-all", a, "-o", self.d / "b.docx")
        self.assertEqual(len(Document(self.d / "b.docx").tables), 0)
        self.assertNotIn("error", run("office_check.py", self.d / "b.docx")[1])


class Excel(Base):
    def book(self, fill, *more, name="in.xlsx"):
        from openpyxl import Workbook
        wb = Workbook()
        wb.active.title = "Data"
        for title in more:
            wb.create_sheet(title)
        fill(wb)
        wb.save(self.d / name)
        return self.d / name

    def load(self, name="out.xlsx"):
        from openpyxl import load_workbook
        return load_workbook(self.d / name, rich_text=True)

    def test_rename_updates_every_reference(self):
        from openpyxl.formatting.rule import FormulaRule
        from openpyxl.workbook.defined_name import DefinedName
        from openpyxl.worksheet.datavalidation import DataValidation

        def fill(wb):
            s = wb["Sum"]
            s["A1"], s["A2"] = "=Data!B2+SUM('Data'!B2:B9)", '=IF(data!B2>0,"Data!B2","[1]")'
            s["A3"], s["A4"] = "='[1]Data'!B2+MyData!B2", '=INDIRECT("Data!B2")'
            s["A5"] = "=SUM(Data:Sum!C1)"
            wb.defined_names["Rates"] = DefinedName("Rates", attr_text="Data!$B$2:$B$9")
            s.add_data_validation(DataValidation("list", formula1="Data!$B$2:$B$9", sqref="C1"))
            s.conditional_formatting.add("D1:D5", FormulaRule(formula=["Data!$B$2>1"]))
        a = self.book(fill, "Sum", "MyData")
        out = self.ok("xlsx_edit.py", a, "--rename-sheet", "Data:New Orders", "--out", self.d / "out.xlsx")
        wb = self.load()
        s = wb["Sum"]
        self.assertEqual(s["A1"].value, "='New Orders'!B2+SUM('New Orders'!B2:B9)")
        self.assertEqual(s["A2"].value, """=IF('New Orders'!B2>0,"Data!B2","[1]")""")
        self.assertEqual(s["A3"].value, "='[1]Data'!B2+MyData!B2")
        self.assertEqual(s["A5"].value, "=SUM('New Orders:Sum'!C1)")
        self.assertEqual(wb.defined_names["Rates"].attr_text, "'New Orders'!$B$2:$B$9")
        self.assertEqual(s.data_validations.dataValidation[0].formula1, "'New Orders'!$B$2:$B$9")
        self.assertEqual([c.rules[0].formula for c in s.conditional_formatting],
                         [["'New Orders'!$B$2>1"]])
        self.assertIn("Sum!A4", out["warnings"][0])
        code, _ = run("xlsx_edit.py", a, "--rename-sheet", "Data:sum", "--out", self.d / "x.xlsx")
        self.assertEqual(code, 1)

    def test_copy_keeps_rules_and_names_what_it_drops(self):
        from openpyxl.formatting.rule import CellIsRule
        from openpyxl.worksheet.datavalidation import DataValidation
        from openpyxl.worksheet.table import Table

        def fill(wb):
            ws = wb.active
            for row in (["a", "b"], [1, 2]):
                ws.append(row)
            ws.add_table(Table(displayName="T1", ref="A1:B2"))
            ws.add_data_validation(DataValidation("list", formula1='"x,y"', sqref="C1"))
            ws.conditional_formatting.add("A1:A5", CellIsRule("greaterThan", ["1"]))
        a = self.book(fill)
        out = self.ok("xlsx_edit.py", a, "--copy-sheet", "Data:Two", "--out", self.d / "out.xlsx")
        two = self.load()["Two"]
        self.assertEqual(len(two.data_validations.dataValidation), 1)
        self.assertEqual(len(list(two.conditional_formatting)), 1)
        self.assertIn("T1", out["warnings"][0])

    def test_columns_through_a_table(self):
        from openpyxl.worksheet.table import Table

        def fill(wb):
            ws = wb.active
            for row in (["Item", "Qty", "Price", "Note"], ["x", 2, 3, "n"], ["y", 4, 5, "m"]):
                ws.append(row)
            ws.add_table(Table(displayName="T1", ref="A1:D3"))
            ws["F1"] = "=SUM(T1[Price])"
        a = self.book(fill)
        self.ok("xlsx_restructure.py", a, "--insert-cols", "C:2", "--out", self.d / "out.xlsx")
        ws = self.load().active
        t = ws.tables["T1"]
        self.assertEqual(t.ref, "A1:F3")
        self.assertEqual([c.name for c in t.tableColumns],
                         ["Item", "Qty", "Column1", "Column2", "Price", "Note"])
        self.assertEqual([c.value for c in ws[1]][:6], [c.name for c in t.tableColumns])
        self.assertEqual(len({c.id for c in t.tableColumns}), 6)
        self.ok("xlsx_restructure.py", a, "--delete-cols", "B", "--out", self.d / "d.xlsx")
        t = self.load("d.xlsx").active.tables["T1"]
        self.assertEqual((t.ref, [c.name for c in t.tableColumns]), ("A1:C3", ["Item", "Price", "Note"]))
        for bad in (("--delete-cols", "C"), ("--delete-rows", "1"), ("--delete-rows", "2:2")):
            code, out = run("xlsx_restructure.py", a, *bad, "--out", self.d / "bad.xlsx")
            self.assertEqual(code, 3, out)
            self.assertFalse((self.d / "bad.xlsx").exists())

    def test_row_shift_follows_the_right_sheet(self):
        from openpyxl.workbook.defined_name import DefinedName
        from openpyxl.worksheet.datavalidation import DataValidation

        def fill(wb):
            ws = wb.active
            for i, f in enumerate(("=Übersicht!B2", "=SUM(Jan:Mar!B2)", "='[1]Price List'!B2",
                                   "=[1]Data!B2", "=B9", "=SUM(Q1:Q4!B2)", "=Jan!B2",
                                   "=SUM(INDEX(A1:A9,2):B9)"), 10):
                ws[f"D{i}"] = f
            wb["Übersicht"]["A1"] = "=Data!B9"
            wb["Jan"]["A1"] = "=SUM(Übersicht!B9,Data!B2:B9)"
            ws.defined_names["Local"] = DefinedName("Local", attr_text="Data!$B$9")
            ws.add_data_validation(DataValidation("list", formula1="$B$5:$B$9", sqref="C1"))
            ws.print_area = "A1:B9"
        a = self.book(fill, "Übersicht", "Jan", "Mar", "Q1", "Q4")
        out = self.ok("xlsx_restructure.py", a, "--sheet", "Data", "--insert-rows", "2",
                      "--out", self.d / "out.xlsx")
        wb = self.load()
        ws = wb["Data"]
        self.assertEqual([ws[f"D{i}"].value for i in range(11, 19)],
                         ["=Übersicht!B2", "=SUM(Jan:Mar!B2)", "='[1]Price List'!B2", "=[1]Data!B2",
                          "=B10", "=SUM(Q1:Q4!B2)", "=Jan!B2", "=SUM(INDEX(A1:A10,2):B10)"])
        self.assertEqual(wb["Übersicht"]["A1"].value, "=Data!B10")
        self.assertEqual(wb["Jan"]["A1"].value, "=SUM(Übersicht!B9,Data!B3:B10)")
        self.assertEqual(ws.defined_names["Local"].attr_text, "Data!$B$10")
        self.assertEqual(ws.data_validations.dataValidation[0].formula1, "$B$6:$B$10")
        self.assertIn("$B$10", ws.print_area)
        self.assertIn("Jan:Mar!B2", out["not_shifted"])
        self.ok("xlsx_restructure.py", a, "--sheet", "Übersicht", "--insert-rows", "2",
                "--out", self.d / "u.xlsx")
        self.assertEqual(self.load("u.xlsx")["Data"]["D10"].value, "=Übersicht!B3")

    def test_partly_bold_cell_survives_and_cross_sheet_dropdown_stops(self):
        from openpyxl.cell.rich_text import CellRichText, TextBlock
        from openpyxl.cell.text import InlineFont

        def fill(wb):
            wb.active["A1"] = CellRichText("Due ", TextBlock(InlineFont(b=True), "Friday"), " noon")
        a = self.book(fill)
        self.ok("xlsx_edit.py", a, "--set", "B1=1", "--out", self.d / "out.xlsx")
        value = self.load().active["A1"].value
        self.assertEqual(str(value), "Due Friday noon")
        self.assertTrue(any(getattr(p, "font", None) and p.font.b for p in value))
        b = self.d / "ext.xlsx"
        with zipfile.ZipFile(a) as src, zipfile.ZipFile(b, "w") as dst:
            for n in src.namelist():
                data = src.read(n)
                if n == "xl/worksheets/sheet1.xml":
                    data = data.replace(b"</worksheet>", b'<extLst><ext uri="{CCE6A557-97BC-4b89-'
                                        b'ADB6-D9C93CAAB3DF}"/></extLst></worksheet>')
                dst.writestr(n, data)
        code, out = run("xlsx_edit.py", b, "--set", "B1=1", "--out", self.d / "x.xlsx")
        self.assertEqual(code, 3)
        self.assertIn("dropdowns", out["error"])

    def test_filter_settings_stay_on_their_column(self):
        def fill(wb):
            ws = wb.active
            for row in (["a", "b", "c"], [1, 2, 3]):
                ws.append(row)
            ws.auto_filter.ref = "A1:C2"
            ws.auto_filter.add_filter_column(2, ["3"])
        a = self.book(fill)
        self.ok("xlsx_restructure.py", a, "--insert-cols", "B", "--out", self.d / "out.xlsx")
        flt = self.load().active.auto_filter
        self.assertEqual((flt.ref, flt.filterColumn[0].colId), ("A1:D2", 3))

    def test_check_does_not_blame_a_range_on_another_sheet(self):
        def fill(wb):
            wb["D"]["D2"], wb["D"]["D3"] = 1, 2
            wb["Data"]["A1"], wb["Data"]["A2"] = "=SUM(D!D2:D3)", "=Gone!A1"
        out = str(run("office_check.py", self.book(fill, "D"))[1])
        self.assertNotIn("empty cell", out)
        self.assertIn("missing sheet 'Gone'", out)


class PowerPoint(Base):
    def deck(self, title="Chart"):
        from pptx import Presentation
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        data = CategoryChartData(number_format="0%")
        data.categories = ["A", "B"]
        data.add_series("Share", (0.12, 0.4))
        chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, 0, 0, 3000000, 3000000, data).chart
        chart.has_title = True
        chart.chart_title.text_frame.text = title
        prs.save(self.d / "in.pptx")
        return self.d / "in.pptx"

    def test_token_in_a_chart_is_reported(self):
        code, out = run("pptx_from_template.py", self.deck("{{Chart Title}}"), self.d / "b.pptx",
                        "--strict")
        self.assertEqual((code, out["unfilled_tokens"]), (1, ["Chart Title"]))

    def test_chart_keeps_its_percent_format(self):
        spec = self.js("c.json", {"slide": 0, "ops": [
            {"op": "update_series", "name": "Share", "values": [0.2, 0.3]}]})
        self.ok("pptx_edit.py", self.deck(), "--chart-data", spec, "--output", self.d / "b.pptx")
        with zipfile.ZipFile(self.d / "b.pptx") as zf:
            name = next(n for n in zf.namelist() if re.match(r"ppt/charts/chart.*\.xml$", n))
            self.assertIn("<c:formatCode>0%</c:formatCode>", zf.read(name).decode())

    def test_duplicate_keeps_background_and_transition(self):
        from lxml import etree
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor(1, 2, 3)
        slide._element.append(etree.fromstring(
            '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>'))
        prs.save(self.d / "in.pptx")
        self.ok("pptx_edit.py", self.d / "in.pptx", "--duplicate-slide", "0", "--output", self.d / "b.pptx")
        twin = Presentation(self.d / "b.pptx").slides[1]
        self.assertEqual(str(twin.background.fill.fore_color.rgb), "010203")
        self.assertEqual([c.tag.rsplit("}")[-1] for c in twin._element],
                         ["cSld", "clrMapOvr", "transition"])


if __name__ == "__main__":
    unittest.main()
