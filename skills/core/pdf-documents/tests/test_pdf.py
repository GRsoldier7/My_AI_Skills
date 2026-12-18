"""Tests on made-up files. Run from the skill folder:
   "$PY" -B -m unittest discover -s tests"""
import io, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

S = Path(__file__).resolve().parent.parent / "scripts"


def run(name, *args, env=None):
    p = subprocess.run([sys.executable, "-B", str(S / name), *map(str, args)], capture_output=True,
                       text=True, timeout=60, env={**os.environ, **(env or {})})
    return p.returncode, p.stdout, p.stderr


class Pdf(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("PDF_TEST_DIR"))
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, name="a.pdf", elements=None, **kw):
        plan = self.d / f"{name}.json"
        plan.write_text(json.dumps({"title": "T", "elements": elements or [
            {"type": "paragraph", "text": "Alpha one"}, {"type": "pagebreak"},
            {"type": "paragraph", "text": "Beta two"}], **kw}), encoding="utf-8")
        rc, out, err = run("pdf_create.py", plan, "-o", self.d / name)
        self.assertEqual(rc, 0, err)
        return self.d / name

    def text(self, path, *extra):
        rc, out, err = run("pdf_read.py", path, "--text", *extra)
        self.assertEqual(rc, 0, err)
        return json.loads(out)["pages"]

    def form(self):
        spec = self.d / "form.json"
        spec.write_text(json.dumps({"title": "F", "fields": [
            {"name": "surname", "type": "text", "label": "Surname", "label_box": [72, 700, 150, 714],
             "entry_box": [160, 696, 260, 716]},
            {"name": "agree", "type": "checkbox", "label": "Agree", "label_box": [72, 660, 150, 674],
             "entry_box": [160, 658, 176, 674]},
            {"name": "size", "type": "dropdown", "label": "Size", "label_box": [72, 580, 150, 594],
             "entry_box": [160, 576, 300, 596], "options": ["small", "large"], "value": "small"}]}))
        self.assertEqual(run("pdf_form_layout.py", spec)[0], 0)
        rc, _, err = run("pdf_make_form.py", spec, "-o", self.d / "form.pdf")
        self.assertEqual(rc, 0, err)
        return self.d / "form.pdf"

    def fill(self, pdf, values, name="filled.pdf", *extra):
        v = self.d / "v.json"
        v.write_text(json.dumps(values))
        return run("pdf_fill_form.py", pdf, "--fields-json", v, "-o", self.d / name, *extra)

    def test_markup_is_plain_text(self):
        p = self.make(elements=[{"type": "paragraph", "text": 'R&D <b>x</b> a < b <img src="/etc/hostname"/>'},
                                {"type": "table", "rows": [["A & B", "C"], ["<i>1</i>", "2"]]}])
        t = self.text(p)[0]
        for bit in ("R&D", "<b>x</b>", "a < b", "<img src=", "A & B", "<i>1</i>"):
            self.assertIn(bit, t)

    def test_long_table_cell_stays_on_page(self):
        import pdfplumber
        p = self.make(elements=[{"type": "table", "rows": [["Item", "Note"], ["x", "word " * 120]]}])
        with pdfplumber.open(p) as pdf:
            for page in pdf.pages:
                self.assertLessEqual(max(w["x1"] for w in page.extract_words()), page.width - 55)

    def test_other_alphabets(self):
        p = self.make(elements=[{"type": "paragraph", "text": "Łódź Привет Ελλάδα"}])
        self.assertIn("Łódź Привет Ελλάδα", self.text(p)[0])

    def test_missing_letter_stops(self):
        plan = self.d / "j.json"
        plan.write_text(json.dumps({"elements": [{"type": "paragraph", "text": "漢字"}]}))
        rc, _, err = run("pdf_create.py", plan, "-o", self.d / "j.pdf")
        self.assertNotEqual(rc, 0)
        self.assertIn("no shape", err)
        self.assertFalse((self.d / "j.pdf").exists())

    def test_web_picture_and_bad_link_refused(self):
        for el in ({"type": "image", "path": "https://example.com/a.png"},
                   {"type": "paragraph", "runs": [{"text": "x", "link": "file:///etc/passwd"}]}):
            plan = self.d / "w.json"
            plan.write_text(json.dumps({"elements": [el]}))
            self.assertNotEqual(run("pdf_create.py", plan, "-o", self.d / "w.pdf")[0], 0)

    def test_page_count_line(self):
        pages = self.text(self.make())
        self.assertIn("Page 1 of 2", pages[0])
        self.assertIn("Page 2 of 2", pages[1])

    def test_existing_file_kept(self):
        a = self.make()
        before = a.read_bytes()
        other = self.make("b.pdf")
        self.assertNotEqual(run("pdf_merge.py", other, other, "-o", a)[0], 0)
        self.assertNotEqual(run("pdf_split.py", a, "--pages", "1", "-o", a, "--overwrite")[0], 0)
        self.assertEqual(a.read_bytes(), before)

    def test_merge_split_rotate(self):
        a, b = self.make(), self.make("b.pdf", [{"type": "paragraph", "text": "Gamma"}])
        self.assertEqual(run("pdf_merge.py", a, b, "-o", self.d / "m.pdf", "--bookmarks")[0], 0)
        self.assertEqual(len(self.text(self.d / "m.pdf")), 3)
        self.assertEqual(run("pdf_split.py", self.d / "m.pdf", "--pages", "3,1", "--rotate", "90", "-o", self.d / "s.pdf")[0], 0)
        rc, out, _ = run("pdf_read.py", self.d / "s.pdf", "--meta")
        self.assertEqual([p["rotation"] for p in json.loads(out)["pages"]], [90, 90])
        self.assertNotEqual(run("pdf_split.py", a, "--pages", "9", "-o", self.d / "z.pdf")[0], 0)

    def test_passwords(self):
        a = self.make()
        pw = self.d / "pw.txt"
        pw.write_text("made-up-secret\n")
        rc, out, err = run("pdf_secure.py", a, "--encrypt", "--password-file", pw, "-o", self.d / "e.pdf")
        self.assertEqual(rc, 0, err)
        self.assertNotIn("made-up-secret", out + err)
        self.assertEqual(run("pdf_read.py", self.d / "e.pdf", "--text")[0], 3)
        self.assertIn("Alpha", self.text(self.d / "e.pdf", "--password-file", pw)[0])
        self.assertEqual(run("pdf_read.py", self.d / "e.pdf", "--text", env={"PDF_PASSWORD": "made-up-secret"})[0], 0)
        self.assertEqual(run("pdf_secure.py", self.d / "e.pdf", "--decrypt", "--password-file", pw, "-o", self.d / "u.pdf")[0], 0)
        self.assertIn("Alpha", self.text(self.d / "u.pdf")[0])
        self.assertNotEqual(run("pdf_secure.py", a, "--encrypt", "--user-password", "x", "-o", self.d / "q.pdf")[0], 0)

    def test_table_without_lines_is_not_hidden(self):
        f = self.make(elements=[{"type": "table", "rows": [["Phase", "Price"], ["Plan", "$1,000"]]}])
        out = json.loads(run("pdf_read.py", f, "--tables")[1])
        if not out["table_count"]:
            self.assertIn("--layout", out["note"])
        self.assertRegex(self.text(f, "--layout")[0], r"Plan {3,}\$1,000")

    def test_owner_limit_respected(self):
        from pypdf import PdfReader, PdfWriter
        from pypdf.constants import UserAccessPermissions as U
        w = PdfWriter()
        w.append(PdfReader(self.make()))
        w.encrypt("", "owner", algorithm="AES-256", permissions_flag=U.PRINT)
        w.write(self.d / "lim.pdf")
        self.assertIn("Alpha", self.text(self.d / "lim.pdf")[0])
        rc, _, err = run("pdf_stamp.py", self.d / "lim.pdf", "--text", "X", "--x", 9, "--y", 9, "-o", self.d / "x.pdf")
        self.assertEqual(rc, 3)
        self.assertIn("does not allow", err)

    def test_form_fill_and_flatten(self):
        f = self.form()
        rc, out, err = self.fill(f, {"surname": "Example", "agree": True, "size": "large"})
        self.assertEqual(rc, 0, err)
        got = json.loads(run("pdf_read.py", self.d / "filled.pdf", "--fields")[1])["fields"]
        self.assertEqual(got["surname"]["value"], "Example")
        self.assertNotEqual(got["agree"]["value"], "/Off")
        self.assertEqual(got["size"]["value"], "large")
        rc, _, err = self.fill(f, {"surname": "Example"}, "flat.pdf", "--flatten")
        self.assertEqual(rc, 0, err)
        rc, _, err = self.fill(f, {"surname": "Example", "agree": True, "size": "large"}, "all.pdf", "--flatten")
        self.assertEqual(rc, 0, err)
        shown = self.text(self.d / "all.pdf")[0]
        self.assertIn("large", shown)      # the new choice, not the one the form came with
        self.assertNotIn("small", shown)
        self.assertIn("small", self.text(self.d / "flat.pdf")[0])  # a field left alone keeps its value
        self.assertIn("Example", self.text(self.d / "flat.pdf")[0])
        self.assertEqual(json.loads(run("pdf_read.py", self.d / "flat.pdf", "--fields")[1])["field_count"], 0)

    def test_form_wrong_input_writes_nothing(self):
        f = self.form()
        for bad in ({"Surname": "x"}, {"size": "huge"}):
            rc, _, err = self.fill(f, bad, "bad.pdf")
            self.assertNotEqual(rc, 0, bad)
            self.assertFalse((self.d / "bad.pdf").exists())
        rc, out, _ = self.fill(f, {"surname": "A very long family name that cannot fit in here"}, "long.pdf")
        self.assertEqual(json.loads(out)["maybe_too_long"], ["surname"])

    def test_xfa_and_signature_stop(self):
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import DictionaryObject, NameObject, TextStringObject
        f = self.form()
        w = PdfWriter()
        w.append(PdfReader(f))
        form = w._root_object["/AcroForm"]
        form[NameObject("/XFA")] = TextStringObject("x")
        w.write(self.d / "xfa.pdf")
        self.assertEqual(self.fill(self.d / "xfa.pdf", {"surname": "x"}, "o.pdf")[0], 6)
        w = PdfWriter()
        w.append(PdfReader(f))
        sig = w._add_object(DictionaryObject({NameObject("/FT"): NameObject("/Sig"),
                                              NameObject("/T"): TextStringObject("sig"),
                                              NameObject("/V"): DictionaryObject({NameObject("/Type"): NameObject("/Sig")})}))
        w._root_object["/AcroForm"].get_object()["/Fields"].append(sig)
        w.write(self.d / "sig.pdf")
        rc, _, err = run("pdf_stamp.py", self.d / "sig.pdf", "--text", "X", "--x", 9, "--y", 9, "-o", self.d / "x.pdf")
        self.assertEqual(rc, 5, err)

    def test_stamp_watermark_on_rotated_page(self):
        import pdfplumber
        a = self.make()
        self.assertEqual(run("pdf_split.py", a, "--pages", "1", "--rotate", "90", "-o", self.d / "r.pdf")[0], 0)
        rc, _, err = run("pdf_stamp.py", self.d / "r.pdf", "--text", "DRAFT Ł", "--x", 50, "--y", 50, "-o", self.d / "st.pdf")
        self.assertEqual(rc, 0, err)
        with pdfplumber.open(self.d / "st.pdf") as pdf:
            pg = pdf.pages[0]
            word = next(w for w in pg.extract_words() if w["text"] == "DRAFT")
            self.assertLess(word["x0"], 60)
            self.assertGreater(word["top"], pg.height - 90)
        rc, _, err = run("pdf_watermark.py", a, "--stamp", self.d / "st.pdf", "-o", self.d / "wm.pdf")
        self.assertEqual(rc, 0, err)

    def test_meta_and_attachments(self):
        a = self.make()
        x = self.d / "x.txt"
        x.write_text("data")
        self.assertEqual(run("pdf_meta.py", a, "--attach", x, "-o", self.d / "at.pdf")[0], 0)
        self.assertEqual(run("pdf_meta.py", self.d / "at.pdf", "--extract-attachments", self.d / "ex")[0], 0)
        self.assertEqual((self.d / "ex" / "x.txt").read_text(), "data")
        self.assertEqual(run("pdf_meta.py", a, "--clear-meta", "-o", self.d / "cl.pdf")[0], 0)
        self.assertNotIn("Title", json.loads(run("pdf_read.py", self.d / "cl.pdf", "--meta")[1])["metadata"])

    def test_attachment_name_cannot_escape(self):
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter()
        w.append(PdfReader(self.make()))
        w.add_attachment("../../evil.txt", b"x")
        w.write(self.d / "ev.pdf")
        rc, out, err = run("pdf_meta.py", self.d / "ev.pdf", "--extract-attachments", self.d / "in" )
        self.assertEqual(rc, 0, err)
        self.assertEqual([p.name for p in (self.d / "in").iterdir()], ["evil.txt"])

    def test_scan_is_reported_and_drawn(self):
        from PIL import Image
        img = self.d / "s.png"
        Image.new("RGB", (400, 300), "white").save(img)
        p = self.make("scan.pdf", [{"type": "image", "path": "s.png"}], page_numbers=False)
        meta = json.loads(run("pdf_read.py", p, "--meta")[1])
        self.assertEqual(meta["likely_scanned_pages"], [1])
        rc, out, err = run("pdf_page_image.py", p, "--out-dir", self.d / "png")
        self.assertEqual(rc, 0, err)
        self.assertTrue((self.d / "png" / "page001.png").stat().st_size > 500)

    def test_not_a_pdf(self):
        (self.d / "n.pdf").write_text("hello")
        rc, _, err = run("pdf_read.py", self.d / "n.pdf", "--text")
        self.assertEqual(rc, 4)
        self.assertNotIn("Traceback", err)

    # Faults found in the second review, one test each.
    def lock(self, src, user, owner=None, **kw):
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter()
        w.append(PdfReader(src))
        w.add_metadata({"/Title": "Plan", "/Author": "Ann"})
        w.encrypt(user_password=user, owner_password=owner or user, algorithm="AES-256", **kw)
        w.write(self.d / "lock.pdf")
        (self.d / "pw").write_text(owner or user)
        return self.d / "lock.pdf"

    def test_choice_without_slash(self):
        spec = self.d / "r.json"
        spec.write_text(json.dumps({"title": "F", "fields": [
            {"name": "agree", "type": "checkbox", "label": "Agree", "label_box": [72, 660, 150, 674],
             "entry_box": [160, 658, 176, 674]},
            {"name": "color", "type": "radio", "label": "Color", "label_box": [72, 620, 150, 634],
             "entry_box": [160, 616, 300, 636], "options": ["red", "blue"]}]}))
        rc, out, err = run("pdf_make_form.py", spec, "-o", self.d / "r.pdf")
        self.assertEqual(rc, 0, err)
        from pypdf import PdfReader
        for given in ("blue", "/blue"):
            (self.d / "v.json").write_text(json.dumps({"color": given, "agree": "Yes"}))
            out = self.d / f"o{len(given)}.pdf"
            rc, _, err = run("pdf_fill_form.py", self.d / "r.pdf", "--fields-json", self.d / "v.json", "-o", out)
            self.assertEqual(rc, 0, err)
            reader = PdfReader(out)
            self.assertEqual(reader.get_fields()["color"]["/V"], "/blue")
            self.assertEqual(reader.get_fields()["agree"]["/V"], "/Yes")
            shown = [str(a.get_object().get("/AS")) for a in reader.pages[0]["/Annots"]]
            self.assertEqual(sorted(shown), ["/Off", "/Yes", "/blue"])

    def test_lock_and_author_stay(self):
        from pypdf import PdfReader
        a, b = self.lock(self.make(), "secret"), self.make("b.pdf")
        pw = ("--password-file", self.d / "pw")
        for n, cmd in enumerate((("pdf_stamp.py", a, "--text", "X", "--x", 9, "--y", 9),
                                 ("pdf_split.py", a, "--pages", "1"), ("pdf_merge.py", a, b),
                                 ("pdf_watermark.py", a, "--stamp", b),
                                 ("pdf_meta.py", a, "--set-meta", "--subject", "S"))):
            out = self.d / f"k{n}.pdf"
            rc, _, err = run(*cmd, *pw, "-o", out)
            self.assertEqual(rc, 0, err)
            self.assertIn("locked with the password", err)
            reader = PdfReader(out)
            self.assertFalse(reader.decrypt(""), cmd[0])
            self.assertTrue(reader.decrypt("secret"), cmd[0])
            self.assertEqual((reader.metadata.title, reader.metadata.author), ("Plan", "Ann"), cmd[0])
        rc, _, err = run("pdf_secure.py", a, "--decrypt", *pw, "-o", self.d / "open.pdf")
        self.assertEqual(rc, 0, err)
        self.assertFalse(PdfReader(self.d / "open.pdf").is_encrypted)
        self.assertEqual(PdfReader(self.d / "open.pdf").metadata.author, "Ann")

    def test_owner_limits_stay(self):
        from pypdf import PdfReader
        from pypdf.constants import UserAccessPermissions as U
        a = self.lock(self.make(), "", "boss", permissions_flag=U.PRINT)
        rc, _, _ = run("pdf_split.py", a, "--pages", "1", "-o", self.d / "x.pdf")
        self.assertEqual(rc, 3)
        rc, _, err = run("pdf_split.py", a, "--pages", "1", "--password-file", self.d / "pw", "-o", self.d / "x.pdf")
        self.assertEqual(rc, 0, err)
        reader = PdfReader(self.d / "x.pdf")
        self.assertTrue(reader.decrypt(""))
        self.assertFalse(reader.user_access_permissions & U.MODIFY)

    def test_clear_meta_still_clears(self):
        from pypdf import PdfReader
        rc, _, err = run("pdf_meta.py", self.lock(self.make(), "s"), "--clear-meta", "--password-file", self.d / "pw", "-o", self.d / "c.pdf")
        self.assertEqual(rc, 0, err)
        reader = PdfReader(self.d / "c.pdf")
        reader.decrypt("s")
        self.assertIsNone((reader.metadata or {}).get("/Author"))

    def test_pictures_all_or_nothing_and_stay_in_folder(self):
        a, out = self.make(), self.d / "png"
        out.mkdir()
        (out / "page002.png").write_text("mine")
        self.assertEqual(run("pdf_page_image.py", a, "--out-dir", out)[0], 4)
        self.assertEqual([p.name for p in out.iterdir()], ["page002.png"])
        self.assertEqual(run("pdf_page_image.py", a, "--out-dir", out, "--prefix", "../x")[0], 4)
        self.assertEqual(list(self.d.glob("x*.png")), [])

    def test_clear_messages(self):
        a, bad = self.make(), self.d / "bad.json"
        bad.write_text("{")
        for cmd in (("pdf_create.py", bad), ("pdf_create.py", self.d / "none.json"), ("pdf_make_form.py", bad),
                    ("pdf_fill_form.py", a, "--fields-json", bad)):
            rc, _, err = run(*cmd, "-o", self.d / "z.pdf")
            self.assertEqual(rc, 4)
            self.assertNotIn("Traceback", err)
        rc, _, err = run("pdf_watermark.py", a, "--stamp", self.lock(a, "s"), "-o", self.d / "z.pdf")
        self.assertEqual(rc, 3)
        self.assertIn("pdf_secure.py --decrypt", err)


if __name__ == "__main__":
    unittest.main()
