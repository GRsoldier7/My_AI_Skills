"""Tests on made-up files. Run: <office-tools python> -B -m unittest discover -s tests"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))


def run(name, *args, timeout=30):
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / name), *map(str, args)],
                       capture_output=True, text=True, timeout=timeout)
    out = (p.stdout.strip() or p.stderr.strip())
    try:
        return p.returncode, json.loads(out)
    except ValueError:
        return p.returncode, {"raw": p.stdout + p.stderr}


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def js(self, name, data):
        p = self.d / name
        p.write_text(json.dumps(data), encoding="utf-8")
        return p

    def ok(self, name, *args):
        code, out = run(name, *args)
        self.assertEqual(code, 0, out)
        return out


class Word(Base):
    def make(self, blocks, **extra):
        out = self.d / "a.docx"
        self.ok("docx_create.py", self.js("s.json", {"blocks": blocks, **extra}), out)
        return out

    def text(self, path):
        return json.dumps(self.ok("docx_read.py", path, "--text"), ensure_ascii=False)

    def test_new_text_contains_old_text(self):
        a = self.make([{"type": "paragraph", "runs": [{"text": "Acme and Ac", "bold": True}, {"text": "me again"}]}])
        r = self.ok("docx_edit.py", "replace", a, "--find", "Acme", "--replace", "Acme LLC", "-o", self.d / "b.docx")
        self.assertEqual(r["replacements"], 2)
        self.assertIn("Acme LLC and Acme LLC again", self.text(self.d / "b.docx"))
        from docx import Document
        self.assertTrue(Document(self.d / "b.docx").paragraphs[0].runs[0].bold)

    def test_text_inside_a_link(self):
        from report_export import _external_link
        from docx import Document
        doc = Document()
        p = doc.add_paragraph("See ")
        _external_link(p, "old site", "https://example.com")
        p.add_run(" now")
        doc.save(self.d / "l.docx")
        self.ok("docx_edit.py", "replace", self.d / "l.docx", "--find", "old site now", "--replace", "new site", "-o", self.d / "m.docx")
        self.assertEqual(Document(self.d / "m.docx").paragraphs[0].text, "See new site")

    def test_not_found_writes_nothing(self):
        a = self.make([{"type": "paragraph", "text": "hello"}])
        code, out = run("docx_edit.py", "replace", a, "--find", "zzz", "--replace", "y", "-o", self.d / "b.docx")
        self.assertEqual(code, 1)
        self.assertFalse((self.d / "b.docx").exists())

    def test_original_is_safe(self):
        a = self.make([{"type": "paragraph", "text": "one"}])
        before = a.read_bytes()
        code, _ = run("docx_edit.py", "replace", a, "--find", "one", "--replace", "two", "-o", a)
        self.assertEqual((code, a.read_bytes()), (1, before))
        self.ok("docx_edit.py", "replace", a, "--find", "one", "--replace", "two", "-o", a, "--overwrite")
        self.ok("docx_edit.py", "replace", a, "--find", "two", "--replace", "three", "-o", a, "--overwrite")
        self.assertEqual((self.d / "a.docx.bak").read_bytes(), before)

    def test_template(self):
        a = self.make([{"type": "paragraph", "text": "Dear {{ name }}, {{name}} owes {{sum}}"}])
        out = self.d / "t.docx"
        code, r = run("docx_template.py", a, self.js("v.json", {"name": "{{name}} Ltd"}), out, "--strict")
        self.assertEqual(code, 1)
        self.assertFalse(out.exists())
        self.ok("docx_template.py", a, self.js("v.json", {"name": "Zoë", "sum": "$5"}), out, "--strict")
        self.assertIn("Dear Zoë, Zoë owes $5", self.text(out))

    def test_comments_and_changes(self):
        a = self.make([{"type": "paragraph", "text": "The price is $100 per hour."}])
        b = self.d / "c.docx"
        self.ok("docx_comments.py", "add", a, "--target", "$100", "--text", "Source?", "--author", "Reviewer", "-o", b)
        c = self.ok("docx_comments.py", "list", b)["comments"]
        self.assertEqual((c[0]["anchored_text"], c[0]["author"]), ("$100", "Reviewer"))
        self.ok("docx_validate.py", b)
        from docx import Document
        from lxml import etree
        doc = Document(a)
        w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        for i, (tag, t, text) in enumerate((("ins", "t", " NEW"), ("del", "delText", " OLD"))):
            doc.paragraphs[0]._p.append(etree.fromstring(
                f'<w:{tag} xmlns:w="{w}" w:id="{i+90}" w:author="X" w:date="2026-01-01T00:00:00Z"><w:r><w:{t} xml:space="preserve">{text}</w:{t}></w:r></w:{tag}>'))
        doc.save(self.d / "r.docx")
        self.assertEqual(len(self.ok("docx_revisions.py", "list", self.d / "r.docx")["revisions"]), 2)
        self.ok("docx_revisions.py", "accept-all", self.d / "r.docx", "-o", self.d / "acc.docx")
        self.ok("docx_revisions.py", "reject-all", self.d / "r.docx", "-o", self.d / "rej.docx")
        self.assertIn("hour. NEW", self.text(self.d / "acc.docx"))
        self.assertNotIn("OLD", self.text(self.d / "acc.docx"))
        self.assertIn("hour. OLD", self.text(self.d / "rej.docx"))

    def test_check(self):
        a = self.make([{"type": "heading", "level": 1, "text": "T"}, {"type": "heading", "level": 3, "text": "Deep"},
                       {"type": "paragraph", "text": "Hi {{client}} TBD"}])
        code, r = run("office_check.py", a)
        self.assertEqual(code, 1)
        self.assertEqual(len(r["problems"]), 3, r)

    def test_cited_report(self):
        (self.d / "r.md").write_text("# T\n\nFact one [1]. See [site](https://example.com/a).\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n## Sources\n\n[1] https://example.com/s — Source\n", encoding="utf-8")
        r = self.ok("report_export.py", self.d / "r.md", "--out-dir", self.d / "out")
        self.assertTrue(r["outputs"]["docx"]["verified"])
        (self.d / "bad.md").write_text("# T\n\nFact [7].\n\n## Sources\n\n[1] https://example.com/s — Source\n", encoding="utf-8")
        self.assertEqual(run("report_export.py", self.d / "bad.md", "--out-dir", self.d / "o2")[0], 2)


class Excel(Base):
    def test_csv_codes_survive(self):
        (self.d / "a.csv").write_text("Zip,Id,Amount,When,Note,Sci\n00501,12345678901234567890,12.50,2026-01-31,=1+1,1E5\n90210,7,-3,2026-02-01,nan,1_000\n", encoding="utf-8")
        r = self.ok("csv_to_xlsx.py", self.d / "a.csv", self.d / "a.xlsx")
        self.assertEqual((r["columns_kept_as_text"], r["formula_like_text_cells"]), (["Zip", "Id"], 1))
        from openpyxl import load_workbook
        ws = load_workbook(self.d / "a.xlsx").active
        rows = [[c.value for c in row] for row in ws["A2:F3"]]
        self.assertEqual([r[0] for r in rows], ["00501", "90210"])
        self.assertEqual(rows[0][1:3], ["12345678901234567890", 12.5])
        self.assertEqual(rows[0][3].isoformat()[:10], "2026-01-31")
        self.assertEqual([r[5] for r in rows] + [rows[1][4]], ["1E5", "1_000", "nan"])
        self.assertNotEqual(ws["E2"].data_type, "f")
        self.ok("xlsx_to_csv.py", self.d / "a.xlsx", self.d / "b.csv")
        self.assertIn("00501,12345678901234567890", (self.d / "b.csv").read_text())

    def book(self):
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Data"
        for row in (["Item", "Qty", "Price", "Total"], ["A", 2, 5, "=B2*C2"], ["B", 3, 7, "=B3*C3"], ["Sum", None, None, "=SUM(D2:D3)"]):
            ws.append(row)
        for letter, width in zip("ABCD", (30, 8, 9, 14)):
            ws.column_dimensions[letter].width = width
        wb.create_sheet("Out")["A1"] = "=Data!D4"
        wb.save(self.d / "w.xlsx")
        return self.d / "w.xlsx"

    def test_restructure(self):
        from openpyxl import load_workbook
        a = self.book()
        self.ok("xlsx_restructure.py", a, "--sheet", "Data", "--insert-cols", "B:1", "--out", self.d / "c.xlsx")
        wb = load_workbook(self.d / "c.xlsx")
        ws = wb["Data"]
        self.assertEqual((ws["E2"].value, ws["E4"].value, wb["Out"]["A1"].value), ("=C2*D2", "=SUM(E2:E3)", "=Data!E4"))
        self.assertEqual([ws.column_dimensions[c].width for c in "ACDE"], [30, 8, 9, 14])
        self.ok("xlsx_restructure.py", a, "--sheet", "Data", "--insert-rows", "3:2", "--out", self.d / "r.xlsx")
        self.assertEqual(load_workbook(self.d / "r.xlsx")["Data"]["D6"].value, "=SUM(D2:D5)")

    def test_grouped_column_widths(self):
        from openpyxl import Workbook, load_workbook
        wb = Workbook()
        ws = wb.active
        ws.append([1, 2, 3, 4, 5])
        for c in "BCD":
            ws.column_dimensions[c].width = 22
        ws.column_dimensions.group("B", "D", hidden=False)
        ws.column_dimensions["E"].width = 40
        wb.save(self.d / "g.xlsx")
        self.ok("xlsx_restructure.py", self.d / "g.xlsx", "--insert-cols", "C:1", "--out", self.d / "h.xlsx")
        ws = load_workbook(self.d / "h.xlsx").active
        self.assertEqual([ws.column_dimensions[c].width for c in "BDEF"], [22, 22, 22, 40])

    def test_edit_and_check(self):
        a = self.book()
        out = self.d / "e.xlsx"
        self.ok("xlsx_edit.py", a, "--sheet", "Data", "--set", "A5=00501", "--set", "B5=42", "--set", "C5==Nope!A1", "--out", out, "--recalc")
        code, r = run("office_check.py", out)
        joined = " ".join(r["problems"])
        self.assertIn("missing sheet 'Nope'", joined)
        self.assertIn("no saved result", joined)
        from openpyxl import load_workbook
        self.assertEqual(load_workbook(out)["Data"]["A5"].value, "00501")

    def test_refuses_to_lose_charts(self):
        spec = {"sheets": [{"name": "D", "rows": [["m", "v"], ["a", 1], ["b", 2]],
                            "charts": [{"type": "bar", "title": "T", "data": "B1:B3", "categories": "A2:A3", "anchor": "D2"}]}]}
        a = self.d / "ch.xlsx"
        self.ok("xlsx_create.py", self.js("s.json", spec), a)
        code, r = run("xlsx_edit.py", a, "--set", "A1=x", "--out", self.d / "n.xlsx")
        self.assertEqual(code, 3, r)
        self.assertFalse((self.d / "n.xlsx").exists())


class Slides(Base):
    def deck(self, slides, **extra):
        out = self.d / "d.pptx"
        self.ok("pptx_create.py", self.js("d.json", {"slides": slides, **extra}), out)
        return out

    def test_wide_layouts_fill_the_slide(self):
        from pptx import Presentation
        a = self.deck([{"layout": "title_content", "title": "Plan", "bullets": ["One", "Two"]}])
        prs = Presentation(a)
        for ph in prs.slides[0].placeholders:
            left, right = ph.left, prs.slide_width - ph.left - ph.width
            self.assertAlmostEqual(left / 914400, right / 914400, delta=0.05)
        self.ok("office_check.py", a)

    def test_groups_tokens_and_growth(self):
        from pptx import Presentation
        from pptx.util import Inches
        prs = Presentation()
        s = prs.slides.add_slide(prs.slide_layouts[6])
        g = s.shapes.add_group_shape()
        g.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(1)).text_frame.text = "For {{ client }} by {{who}}"
        prs.save(self.d / "t.pptx")
        out = self.d / "o.pptx"
        code, r = run("pptx_from_template.py", self.d / "t.pptx", out, "--values", self.js("v.json", {"client": "Acme"}), "--strict")
        self.assertEqual((code, r["unfilled_tokens"], out.exists()), (1, ["who"], False))
        self.ok("pptx_from_template.py", self.d / "t.pptx", out, "--values", self.js("v.json", {"client": "Acme", "who": "Us"}), "--strict")
        self.ok("pptx_edit.py", out, "--replace-text", "Acme", "Acme LLC", "--output", self.d / "p.pptx")
        self.assertIn("For Acme LLC by Us", json.dumps(self.group_text(self.d / "p.pptx")))

    def group_text(self, path):
        from pptx import Presentation
        from pptx_edit import iter_text_frames
        return [t.text for s in Presentation(path).slides for t in iter_text_frames(s)]

    def test_check_finds_layout_faults(self):
        a = self.deck([{"layout": "title_content", "title": "T", "bullets": ["word " * 60] * 6,
                        "images": [], "shapes": [{"type": "rectangle", "left": 12, "top": 1, "width": 4, "height": 1, "text": "off"}]},
                       {"layout": "title_content", "title": "Only title"}])
        code, r = run("office_check.py", a)
        text = " ".join(r["problems"])
        for part in ("past the slide edge", "too long for its box", "empty placeholder"):
            self.assertIn(part, text)

    def test_chart_and_reorder(self):
        a = self.deck([{"layout": "title_only", "title": "A", "charts": [{"type": "bar", "categories": ["Q1", "Q2"], "series": {"N": [1, 2]}}]},
                       {"layout": "title_only", "title": "B"}])
        self.ok("pptx_edit.py", a, "--chart-data", self.js("c.json", {"slide": 0, "chart": 0, "ops": [{"op": "update_series", "name": "N", "values": [5, 6]}]}),
                "--move-slide", 1, 0, "--output", self.d / "b.pptx")
        out = json.dumps(self.ok("pptx_read.py", self.d / "b.pptx", "--outline"))
        self.assertIn("[5.0, 6.0]", out)
        self.assertLess(out.index('"B"'), out.index('"A"'))


if __name__ == "__main__":
    unittest.main()
