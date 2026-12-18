"""Faults found in the last review, one test each. All files are made up."""
import io
import json
import unittest

from test_pdf import Pdf as _Base, run


class Looks(_Base):
    def raw_form(self, fields, name="raw.pdf"):
        """A small form with exactly the given field entries: {name: pdf text}."""
        objs = ["", "<< /Type /Pages /Kids [4 0 R] /Count 1 /MediaBox [0 0 400 500] >>",
                "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>", ""]
        for key, extra in fields.items():
            objs.append(f"<< /Type /Annot /Subtype /Widget /T ({key}) /F 4 {extra} >>")
        refs = " ".join(f"{i} 0 R" for i in range(5, len(objs) + 1))
        objs[0] = (f"<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [{refs}] "
                   "/DA (/Helv 12 Tf 0 g) /DR << /Font << /Helv 3 0 R >> >> >> >>")
        objs[3] = f"<< /Type /Page /Parent 2 0 R /Annots [{refs}] >>"
        out, spots = b"%PDF-1.7\n", []
        for i, obj in enumerate(objs, 1):
            spots.append(len(out))
            out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin1")
        at = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(b"%010d 00000 n \n" % s for s in spots)
        out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{at}\n%%EOF\n".encode()
        (self.d / name).write_bytes(out)
        return self.d / name

    def values(self, data):
        (self.d / "v.json").write_text(json.dumps(data), encoding="utf-8")
        return self.d / "v.json"

    def drawn(self, path, page=0):
        """What a reader sees, fields included: {word: (x, y)} as shown."""
        import pdfplumber
        import pypdfium2
        doc = pypdfium2.PdfDocument(path)
        if doc.get_formtype():
            doc.init_forms()
            doc[page].flatten()
        buf = io.BytesIO()
        doc.save(buf)
        with pdfplumber.open(buf) as pdf:
            shown = pdf.pages[page]
            return {w["text"]: (round(w["x0"]), round(shown.height - w["bottom"]))
                    for w in shown.extract_words()}

    def test_dropdown_shows_the_label_and_stores_the_code(self):
        from pypdf import PdfReader
        form = self.raw_form({"land": "/Rect [20 280 200 305] /FT /Ch /Ff 131072 "
                                      "/Opt [[(DE) (Germany)] [(PL) (Polska)]]"})
        for given in ("DE", "Germany"):
            for extra in ((), ("--flatten",)):
                with self.subTest((given, extra)):
                    rc, _, err = run("pdf_fill_form.py", form, "--fields-json", self.values({"land": given}),
                                     "-o", self.d / "o.pdf", "--overwrite", *extra)
                    self.assertEqual(rc, 0, err)
                    self.assertIn("Germany", self.drawn(self.d / "o.pdf"))
                    self.assertNotIn("DE", self.drawn(self.d / "o.pdf"))
                    if not extra:
                        self.assertEqual(PdfReader(self.d / "o.pdf").get_fields()["land"]["/V"], "DE")

    def test_right_to_left_text_stops(self):
        form = self.raw_form({"n": "/Rect [20 280 200 305] /FT /Tx"})
        plan = self.d / "plan.json"
        for word in ("שלום", "مرحبا"):
            plan.write_text(json.dumps({"title": "T", "elements": [{"type": "paragraph", "text": word}]}))
            for cmd in (("pdf_fill_form.py", form, "--fields-json", self.values({"n": word})),
                        ("pdf_stamp.py", form, "--text", word, "--x", 9, "--y", 9),
                        ("pdf_stamp.py", form, "--text", word, "--x", 9, "--y", 9, "--font", "Courier"),
                        ("pdf_create.py", plan)):
                with self.subTest((word, cmd[0])):
                    self.assertEqual(run(*cmd, "-o", self.d / "o.pdf")[0], 3)
                    self.assertFalse((self.d / "o.pdf").exists())

    def test_stamp_on_a_turned_page_moves_nothing_else(self):
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import RectangleObject
        mark = self.make("mark.pdf", [{"type": "paragraph", "text": "MARK"}])
        base = PdfReader(self.raw_form({"n": "/Rect [20 280 200 305] /FT /Tx /V (Answer)"}))
        for turn in (0, 90, 180, 270):
            w = PdfWriter(clone_from=base)
            w.pages[0].rotate(turn)
            w.pages[0].mediabox = RectangleObject((10, 20, 410, 520))
            w.write(self.d / f"t{turn}.pdf")
            for cmd in (("pdf_stamp.py", self.d / f"t{turn}.pdf", "--text", "COPY", "--x", 50, "--y", 30),
                        ("pdf_stamp.py", self.d / f"t{turn}.pdf", "--text", "COPY", "--x", 50, "--y", 30, "--under"),
                        ("pdf_watermark.py", self.d / f"t{turn}.pdf", "--stamp", mark)):
                with self.subTest((turn, cmd[0])):
                    rc, _, err = run(*cmd, "-o", self.d / "o.pdf", "--overwrite")
                    self.assertEqual(rc, 0, err)
                    page = PdfReader(self.d / "o.pdf").pages[0]
                    self.assertEqual(page.rotation, turn)
                    self.assertEqual([float(v) for v in page["/Annots"][0].get_object()["/Rect"]],
                                     [20, 280, 200, 305])
                    if "COPY" in cmd and turn:
                        import pdfplumber
                        with pdfplumber.open(self.d / "o.pdf") as pdf:
                            shown = pdf.pages[0]
                            chars = [c for c in shown.chars if c["text"] in "COPY"]
                            self.assertEqual("".join(c["text"] for c in chars), "COPY")
                            self.assertTrue(all(c["upright"] for c in chars) or turn == 180)

    def test_stamp_lands_inside_a_page_box_that_starts_elsewhere(self):
        from pypdf import PdfWriter
        from pypdf.generic import RectangleObject
        for turn in (0, 90, 180, 270):
            w = PdfWriter(clone_from=self.raw_form({"n": "/Rect [60 280 200 305] /FT /Tx"}))
            w.pages[0].mediabox = RectangleObject((50, 100, 350, 550))
            w.pages[0].rotate(turn)
            w.write(self.d / "t.pdf")
            with self.subTest(turn):
                rc, _, err = run("pdf_stamp.py", self.d / "t.pdf", "--text", "COPY", "--x", 20,
                                 "--y", 30, "-o", self.d / "o.pdf", "--overwrite")
                self.assertEqual(rc, 0, err)
                import pypdfium2
                page = pypdfium2.PdfDocument(self.d / "o.pdf")[0]
                grey = page.render().to_pil().convert("L")
                ink = grey.point(lambda v: 255 if v < 200 else 0).getbbox()
                self.assertIsNotNone(ink, "nothing to see")
                self.assertAlmostEqual(ink[0], 20, delta=4)
                self.assertAlmostEqual(grey.height - ink[3], 30, delta=5)

    def test_list_box_with_codes_stops_cleanly(self):
        kinds = "/Rect [20 400 220 460] /FT /Ch /Opt [[(DE) (Germany)] [(FR) (France)]]"
        form = self.raw_form({"codes": kinds, "name": "/Rect [20 300 220 325] /FT /Tx"})
        for value in ("FR", "France", ["FR"]):
            with self.subTest(value):
                rc, _, err = run("pdf_fill_form.py", form, "--fields-json",
                                 self.values({"codes": value}), "-o", self.d / "o.pdf")
                self.assertNotEqual(rc, 0)
                self.assertNotIn("Traceback", err)
                self.assertFalse((self.d / "o.pdf").exists())
        rc, _, err = run("pdf_fill_form.py", form, "--fields-json", self.values({"name": "Anna"}),
                         "-o", self.d / "o.pdf")
        self.assertEqual(rc, 0, err)

    def test_turned_and_secret_fields(self):
        form = self.raw_form({"up": "/Rect [20 100 45 300] /FT /Tx /MK << /R 90 >>",
                              "pin": "/Rect [80 280 200 305] /FT /Tx /Ff 8192"})
        rc, _, err = run("pdf_fill_form.py", form, "--fields-json", self.values({"up": "Tall", "pin": "1234"}),
                         "--flatten", "-o", self.d / "o.pdf")
        self.assertEqual(rc, 0, err)
        import pdfplumber
        with pdfplumber.open(self.d / "o.pdf") as pdf:
            chars = pdf.pages[0].chars
        tall = [c for c in chars if c["text"] in "Tal"]
        self.assertEqual(len(tall), 4)
        self.assertTrue(all(not c["upright"] and 20 <= c["x0"] <= 45 for c in tall))
        self.assertEqual([c["text"] for c in chars if c["x0"] > 60], list("****"))

    def test_fields_on_a_turned_page_keep_their_shape(self):
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import NameObject, NumberObject
        fields = {"left": "/Rect [20 400 220 425] /FT /Tx /MK << /BC [0 0 1] >>",
                  "right": "/Rect [20 360 220 385] /FT /Tx /Q 2",
                  "comb": "/Rect [20 320 220 345] /FT /Tx /Ff 16777216 /MaxLen 8",
                  "pick": "/Rect [20 280 220 305] /FT /Ch /Ff 131072 /Opt [(Blue) (Red)]"}
        data = self.values({"left": "Anna", "right": "Bert", "comb": "C123", "pick": "Blue"})
        for inherited in (False, True):
            for turn in (0, 90, 180, 270):
                with self.subTest((turn, inherited)):
                    w = PdfWriter(clone_from=self.raw_form(fields))
                    page = w.pages[0]
                    (page["/Parent"].get_object() if inherited else page)[
                        NameObject("/Rotate")] = NumberObject(turn)
                    w.write(self.d / "t.pdf")
                    rc, _, err = run("pdf_fill_form.py", self.d / "t.pdf", "--fields-json", data,
                                     "-o", self.d / "o.pdf", "--overwrite")
                    self.assertEqual(rc, 0, err)
                    page = PdfReader(self.d / "o.pdf").pages[0]
                    self.assertEqual(page.rotation, turn)
                    for ref in page["/Annots"]:
                        box = [float(v) for v in ref.get_object()["/AP"]["/N"]["/BBox"]]
                        self.assertEqual(box, [0, 0, 200, 25], ref.get_object()["/T"])

    def test_split_and_merge_protect_answers(self):
        a = self.form()
        self.fill(a, {"surname": "Example"}, "one.pdf")
        self.fill(a, {"surname": "Other"}, "two.pdf")
        other = self.make("plain.pdf")
        for cmd, want in ((("pdf_split.py", self.d / "one.pdf", "--pages", "1"), 3),
                          (("pdf_merge.py", self.d / "one.pdf", self.d / "two.pdf"), 3),
                          (("pdf_merge.py", self.d / "one.pdf", other), 0),
                          (("pdf_merge.py", other, other), 0)):
            with self.subTest(cmd):
                rc, _, err = run(*cmd, "-o", self.d / "o.pdf", "--overwrite")
                self.assertEqual(rc, want, err)
        for n in ("one", "two"):
            rc, _, err = run("pdf_fill_form.py", self.d / f"{n}.pdf", "--fields-json", self.values({}),
                             "--flatten", "-o", self.d / f"{n}-flat.pdf")
            self.assertEqual(rc, 0, err)
        self.assertEqual(run("pdf_merge.py", self.d / "one-flat.pdf", self.d / "two-flat.pdf",
                             "-o", self.d / "both.pdf")[0], 0)
        pages = self.text(self.d / "both.pdf")
        self.assertIn("Example", pages[0])
        self.assertIn("Other", pages[1])
        from pypdf import PdfReader
        self.assertEqual(run("pdf_merge.py", self.d / "one.pdf", other, "-o", self.d / "k.pdf")[0], 0)
        self.assertEqual(PdfReader(self.d / "k.pdf").get_fields()["surname"]["/V"], "Example")


if __name__ == "__main__":
    unittest.main()
