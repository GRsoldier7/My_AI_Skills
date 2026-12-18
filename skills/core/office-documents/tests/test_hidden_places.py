"""Faults found in the second review, one test each. All files are made up."""
import pathlib
import sys
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_office import Base, run  # noqa: E402

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"')
BY = 'w:author="Ann" w:date="2026-01-01T00:00:00Z"'


def r(text, props=""):
    return f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{text}</w:t></w:r>'


class Word(Base):
    def doc(self, *body, name="in.docx"):
        from docx import Document
        from lxml import etree
        d = Document()
        for el in reversed(etree.fromstring(f"<x {NS}>{''.join(body)}</x>")):
            d.element.body.insert(0, el)
        d.save(self.d / name)
        return self.d / name

    def body(self, path):
        return self.ok("docx_read.py", path, "--text")

    HIDDEN = (
        f'<w:sdt><w:sdtContent><w:p>{r("Acme in block")}</w:p></w:sdtContent></w:sdt>',
        f'<w:p>{r("By ")}<w:sdt><w:sdtContent>{r("Acme")}</w:sdtContent></w:sdt></w:p>',
        f'<w:p><w:ins w:id="1" {BY}>{r("Acme inserted")}</w:ins></w:p>',
        '<w:p><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:txbxContent>'
        f'<w:p>{r("Acme box")}</w:p></w:txbxContent></mc:Choice><mc:Fallback><w:txbxContent>'
        f'<w:p>{r("Acme box")}</w:p></w:txbxContent></mc:Fallback></mc:AlternateContent></w:r></w:p>',
    )

    def test_replace_reaches_every_visible_place(self):
        a, b = self.doc(*self.HIDDEN), self.d / "b.docx"
        out = self.ok("docx_edit.py", "replace", a, "--find", "Acme", "--replace", "Acme LLC", "-o", b)
        self.assertEqual(out["replacements"], 4)
        raw = zipfile.ZipFile(b).read("word/document.xml").decode()
        self.assertEqual(raw.count("Acme"), raw.count("Acme LLC"))
        self.assertNotIn("LLC LLC", raw)

    def test_text_that_stays_is_reported(self):
        a = self.doc(f'<w:p>{r("Acme")}<w:del w:id="1" {BY}><w:r><w:delText>Acme</w:delText></w:r></w:del></w:p>')
        code, out = run("docx_edit.py", "replace", a, "--find", "Acme", "--replace", "Bolt", "-o", self.d / "b.docx")
        self.assertEqual((code, out["ok"], out["still_there"]), (3, False, {"word/document.xml": 1}))

    def test_read_shows_hidden_places(self):
        out = self.body(self.doc(*self.HIDDEN))
        self.assertIn("By Acme", out["body"])
        self.assertIn("Acme inserted", out["body"])
        self.assertIn("Acme in block", out["other"])
        self.assertEqual(out["other"].count("Acme box"), 1)

    def test_footnote(self):
        a, b = self.doc(f'<w:p>{r("x")}</w:p>'), self.d / "n.docx"
        with zipfile.ZipFile(a) as src, zipfile.ZipFile(b, "w") as dst:
            for name in src.namelist():
                data = src.read(name)
                if name == "[Content_Types].xml":
                    data = data.replace(b"</Types>", b'<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/></Types>')
                if name == "word/_rels/document.xml.rels":
                    data = data.replace(b"</Relationships>", b'<Relationship Id="rId99" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/></Relationships>')
                dst.writestr(name, data)
            dst.writestr("word/footnotes.xml", f'<w:footnotes {NS}><w:footnote w:id="2"><w:p>{r("See Acme")}</w:p></w:footnote></w:footnotes>')
        self.ok("docx_edit.py", "replace", b, "--find", "Acme", "--replace", "Bolt", "-o", self.d / "c.docx")
        self.assertIn("See Bolt", self.body(self.d / "c.docx")["other"])

    def test_template_in_hidden_places_and_empty_value(self):
        a = self.doc(*(h.replace("Acme", "{{who}}") for h in self.HIDDEN))
        out = self.ok("docx_template.py", a, self.js("v.json", {"who": "Bolt"}), self.d / "b.docx")
        self.assertNotIn("{{", str(self.body(self.d / "b.docx")))
        self.assertTrue(out["ok"])
        code, out = run("docx_template.py", a, self.js("n.json", {"who": None}), self.d / "c.docx")
        self.assertEqual(code, 1)
        self.assertFalse((self.d / "c.docx").exists())

    def test_replace_keeps_format_break_and_tab(self):
        a = self.doc(f'<w:p>{r("Dear ", "<w:b/>")}<w:r><w:t>Ac</w:t></w:r>{r("me", "<w:i/>")}<w:r><w:br/><w:t>end</w:t></w:r></w:p>')
        self.ok("docx_edit.py", "replace", a, "--find", "Acme", "--replace", "Bolt", "-o", self.d / "b.docx")
        from docx import Document
        p = Document(self.d / "b.docx").paragraphs[0]
        self.assertEqual(p.text, "Dear Bolt\nend")
        self.assertTrue(p.runs[0].bold)
        self.assertFalse(p.runs[1].bold)

    def test_moves_and_format_changes(self):
        a = self.doc(
            f'<w:p><w:moveFromRangeStart w:id="1" w:name="m" {BY}/><w:moveFrom w:id="2" {BY}>{r("MOVED")}</w:moveFrom><w:moveFromRangeEnd w:id="1"/>{r("one")}</w:p>',
            f'<w:p>{r("two ")}<w:moveToRangeStart w:id="3" w:name="m" {BY}/><w:moveTo w:id="4" {BY}>{r("MOVED")}</w:moveTo><w:moveToRangeEnd w:id="3"/></w:p>',
            f'<w:p><w:pPr><w:jc w:val="center"/><w:pPrChange w:id="5" {BY}><w:pPr><w:jc w:val="left"/></w:pPr></w:pPrChange></w:pPr>'
            f'{r("bold", f"<w:b/><w:rPrChange w:id=%s6%s {BY}><w:rPr/></w:rPrChange>" % (chr(34), chr(34)))}</w:p>')
        self.assertEqual(len(self.ok("docx_revisions.py", "list", a)["revisions"]), 4)
        for action, first, second, align in (("accept-all", "one", "two MOVED", "center"), ("reject-all", "MOVEDone", "two ", "left")):
            b = self.d / f"{action}.docx"
            self.ok("docx_revisions.py", action, a, "-o", b)
            self.assertEqual(self.body(b)["body"][:2], [first, second])
            raw = zipfile.ZipFile(b).read("word/document.xml").decode()
            self.assertNotRegex(raw, "w:move|PrChange")
            self.assertIn(f'w:jc w:val="{align}"', raw)
            self.assertEqual("<w:b/>" in raw, action == "accept-all")

    def test_paragraph_marks_and_rows(self):
        mark = '<w:p><w:pPr><w:rPr><w:{0} w:id="{1}" ' + BY + '/></w:rPr></w:pPr>{2}</w:p>'
        row = '<w:tr><w:trPr><w:{0} w:id="{1}" ' + BY + '/></w:trPr><w:tc><w:p>{2}</w:p></w:tc></w:tr>'
        a = self.doc(mark.format("del", 1, r("A ")), f'<w:p>{r("B")}</w:p>',
                     f'<w:tbl>{row.format("ins", 2, r("new row"))}{row.format("del", 3, r("old row"))}</w:tbl>')
        self.ok("docx_revisions.py", "accept-all", a, "-o", self.d / "y.docx")
        self.assertEqual(self.body(self.d / "y.docx")["body"][0], "A B")
        self.assertIn("new row", str(self.body(self.d / "y.docx")))
        self.assertNotIn("old row", str(self.body(self.d / "y.docx")))
        self.ok("docx_revisions.py", "reject-all", a, "-o", self.d / "n.docx")
        self.assertEqual(self.body(self.d / "n.docx")["body"][:2], ["A ", "B"])
        self.assertIn("old row", str(self.body(self.d / "n.docx")))
        self.assertNotIn("new row", str(self.body(self.d / "n.docx")))

    def test_what_cannot_be_resolved_is_reported(self):
        a = self.doc(f'<w:tbl><w:tr><w:tc><w:tcPr><w:cellIns w:id="1" {BY}/></w:tcPr><w:p>{r("x")}</w:p></w:tc></w:tr></w:tbl>')
        code, out = run("docx_revisions.py", "accept-all", a, "-o", self.d / "b.docx")
        self.assertEqual((code, out["not_resolved"]), (3, {"table cell change": 1}))

    def test_negative_index_and_broken_files(self):
        a = self.doc(f'<w:p>{r("keep")}</w:p>')
        self.assertEqual(run("docx_edit.py", "delete", a, "--index", "-1", "-o", self.d / "b.docx")[0], 1)
        self.assertFalse((self.d / "b.docx").exists())
        bad = self.d / "bad.docx"
        bad.write_text("no")
        for name in ("docx_read.py", "pptx_read.py", "xlsx_read.py", "office_check.py"):
            for path in (bad, self.d / "none.docx"):
                code, out = run(name, path)
                self.assertNotEqual(code, 0, name)
                self.assertNotIn("Traceback", str(out))

    def test_pictures_never_replace_files(self):
        from docx import Document
        import struct, zlib
        chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        png = self.d / "p.png"
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                        + chunk(b"IDAT", zlib.compress(b"\0\0\0\0")) + chunk(b"IEND", b""))
        d = Document()
        d.add_picture(str(png))
        d.save(self.d / "i.docx")
        out = self.d / "img"
        self.ok("docx_read.py", self.d / "i.docx", "--images", out)
        for f in out.iterdir():
            f.write_text("mine")
        self.assertEqual(run("docx_read.py", self.d / "i.docx", "--images", out)[0], 1)
        self.assertEqual({f.read_text() for f in out.iterdir()}, {"mine"})


class Excel(Base):
    def book(self):
        from openpyxl import Workbook
        from openpyxl.worksheet.formula import ArrayFormula
        from openpyxl.worksheet.table import Table
        wb = Workbook()
        ws = wb.active
        ws.title = "Data"
        for row in (["Item", "Cost"], ["a", 1], ["b", 2], ["Total", "=SUM(B2:B3)"]):
            ws.append(row)
        ws.add_table(Table(displayName="T", ref="A1:B3"))
        ws["D4"] = "site"
        ws["D4"].hyperlink = "https://example.com/four"
        ws["D3"] = "gone"
        ws["D3"].hyperlink = "https://example.com/three"
        ws["F4"] = ArrayFormula("F4", "=SUM(B2:B3*1)")
        other = wb.create_sheet("Other")
        other["A1"] = "jump"
        other["A1"].hyperlink = "#x"
        other["A1"].hyperlink.target, other["A1"].hyperlink.location = None, "Data!D4"
        wb.save(self.d / "a.xlsx")
        return self.d / "a.xlsx"

    def test_row_under_a_table_is_safe(self):
        a = self.book()
        for row in ('T=["c", 3]', 'T=["c", 3, 4]'):
            code, _ = run("xlsx_edit.py", a, "--sheet", "Data", "--table-append", row, "--out", self.d / "b.xlsx")
            self.assertNotEqual(code, 0)
            self.assertFalse((self.d / "b.xlsx").exists())

    def test_links_move_with_their_cells(self):
        from openpyxl import load_workbook
        a = self.book()
        self.ok("xlsx_restructure.py", a, "--sheet", "Data", "--insert-rows", "2", "--out", self.d / "b.xlsx")
        wb = load_workbook(self.d / "b.xlsx")
        ws = wb["Data"]
        self.assertEqual(ws["D5"].hyperlink.target, "https://example.com/four")
        self.assertEqual(ws["D4"].hyperlink.target, "https://example.com/three")
        self.assertIsNone(ws["D3"].hyperlink)
        self.assertEqual(wb["Other"]["A1"].hyperlink.location, "Data!D5")
        self.assertEqual((ws["F5"].value.ref, ws["F5"].value.text), ("F5", "=SUM(B3:B4*1)"))
        self.ok("xlsx_restructure.py", a, "--sheet", "Data", "--delete-rows", "3", "--out", self.d / "c.xlsx")
        ws = load_workbook(self.d / "c.xlsx")["Data"]
        self.assertEqual(ws["D3"].hyperlink.target, "https://example.com/four")
        self.assertIsNone(ws["D4"].hyperlink)


class Slides(Base):
    def test_replace_keeps_links_fonts_and_breaks(self):
        from pptx import Presentation
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Acme plan"
        p = slide.placeholders[1].text_frame.paragraphs[0]
        for text, bold in (("For Ac", True), ("me and ", False)):
            run_ = p.add_run()
            run_.text, run_.font.bold = text, bold
        link = p.add_run()
        link.text, link.hyperlink.address = "our site", "https://example.com"
        p.add_line_break()
        p.add_run().text = "last"
        prs.save(self.d / "a.pptx")
        self.ok("pptx_edit.py", self.d / "a.pptx", "--replace-text", "Acme", "Acme LLC", "--output", self.d / "b.pptx")
        p = Presentation(self.d / "b.pptx").slides[0].placeholders[1].text_frame.paragraphs[0]
        self.assertEqual(p.text, "For Acme LLC and our site\vlast")
        self.assertEqual([x.font.bold for x in p.runs][:2], [True, False])
        self.assertEqual(p.runs[2].hyperlink.address, "https://example.com")

    def test_chart_text_that_stays_is_reported(self):
        from pptx import Presentation
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = "Acme"
        data = CategoryChartData()
        data.categories = ["Q1"]
        data.add_series("Acme", (1,))
        slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, 0, 0, 3000000, 3000000, data)
        prs.save(self.d / "a.pptx")
        code, out = run("pptx_edit.py", self.d / "a.pptx", "--replace-text", "Acme", "Bolt", "--output", self.d / "b.pptx")
        self.assertEqual((code, out["ok"]), (3, False))
        self.assertTrue(any("chart" in k for k in out["still_there"]))

    def test_slide_number_is_not_an_empty_box(self):
        from pptx import Presentation
        prs = Presentation()
        prs.slides.add_slide(prs.slide_layouts[6])
        prs.save(self.d / "a.pptx")
        self.ok("pptx_edit.py", self.d / "a.pptx", "--enable-slide-number", "0", "--output", self.d / "b.pptx")
        self.assertNotIn("empty placeholder", str(run("office_check.py", self.d / "b.pptx")))


if __name__ == "__main__":
    unittest.main()
