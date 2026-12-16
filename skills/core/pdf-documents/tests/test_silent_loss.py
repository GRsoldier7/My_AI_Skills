"""One test per fault that lost something without saying so. Made-up files only."""
import io, json, unittest

from test_pdf import Pdf as _Base, run


class Kept(_Base):
    def rich(self, name="rich.pdf", files=(("a.txt", b"AAA"), ("b.txt", b"BBB"))):
        """Form values, two attachments, a bookmark."""
        from pypdf import PdfReader, PdfWriter
        for old in ("form.pdf", "src.pdf"):
            (self.d / old).unlink(missing_ok=True)
        self.fill(self.form(), {"surname": "Example", "agree": True, "size": "large"}, "src.pdf")
        w = PdfWriter(clone_from=PdfReader(self.d / "src.pdf"))
        for n, data in files:
            w.add_attachment(n, data)
        w.add_outline_item("Chapter", 0)
        w.add_metadata({"/Author": "Secret Ann"})
        w.write(self.d / name)
        return self.d / name

    def files(self, path, password=None):
        from pypdf import PdfReader
        r = PdfReader(path)
        if password:
            r.decrypt(password)
        return {n: (d[0] if isinstance(d, list) else d) for n, d in r.attachments.items()}, r

    def test_everything_survives_whole_file_work(self):
        src, stamp = self.rich(), self.make("stamp.pdf")
        (self.d / "pw").write_text("secret")
        (self.d / "c.txt").write_bytes(b"CCC")
        jobs = {"stamp": ("pdf_stamp.py", src, "--text", "X", "--x", 9, "--y", 9),
                "mark": ("pdf_watermark.py", src, "--stamp", stamp),
                "set": ("pdf_meta.py", src, "--set-meta", "--title", "New"),
                "clear": ("pdf_meta.py", src, "--clear-meta"),
                "attach": ("pdf_meta.py", src, "--attach", self.d / "c.txt"),
                "lock": ("pdf_secure.py", src, "--encrypt", "--password-file", self.d / "pw")}
        for name, cmd in jobs.items():
            with self.subTest(name):
                out = self.d / f"o-{name}.pdf"
                rc, _, err = run(*cmd, "-o", out)
                self.assertEqual(rc, 0, err)
                found, r = self.files(out, "secret" if name == "lock" else None)
                want = {"a.txt": b"AAA", "b.txt": b"BBB"}
                if name == "attach":
                    want["c.txt"] = b"CCC"
                self.assertEqual(found, want)
                self.assertEqual(r.get_fields()["surname"]["/V"], "Example")
                self.assertEqual([o["/Title"] for o in r.outline], ["Chapter"])
        self.assertNotIn(b"Secret Ann", (self.d / "o-clear.pdf").read_bytes())
        self.assertEqual(run("pdf_meta.py", src, "--attach", self.d / "nope", "-o", self.d / "n.pdf")[0], 4)

    def test_stamped_form_still_shows_answers(self):
        import pypdfium2
        src = self.rich()
        self.assertEqual(run("pdf_stamp.py", src, "--text", "X", "--x", 9, "--y", 9, "-o", self.d / "s.pdf")[0], 0)
        rc, _, err = run("pdf_fill_form.py", self.d / "s.pdf", "--fields-json", self.j({"agree": True}),
                         "--flatten", "-o", self.d / "flat.pdf")
        self.assertEqual(rc, 0, err)
        self.assertIn("Example", self.text(self.d / "flat.pdf")[0])

    def j(self, data, name="vals.json"):
        (self.d / name).write_text(json.dumps(data), encoding="utf-8")
        return self.d / name

    def test_stamp_only_marks_the_chosen_page_when_pages_share_content(self):
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter(clone_from=PdfReader(self.make()))
        first, second = w.pages[0], w.pages[1]
        from pypdf.generic import NameObject
        for key in ("/Contents", "/Resources"):
            second[NameObject(key)] = first.raw_get(key)
        w.write(self.d / "shared.pdf")
        rc, _, err = run("pdf_stamp.py", self.d / "shared.pdf", "--text", "DRAFT", "--x", 50, "--y", 50,
                         "--pages", "1", "-o", self.d / "o.pdf")
        self.assertEqual(rc, 0, err)
        pages = self.text(self.d / "o.pdf")
        self.assertIn("DRAFT", pages[0])
        self.assertNotIn("DRAFT", pages[1])

    def test_merge_keeps_attachments_and_bookmarks_split_says_so(self):
        a, b = self.rich("a.pdf"), self.rich("b.pdf", (("a.txt", b"other"),))
        self.assertEqual(run("pdf_merge.py", a, b, "-o", self.d / "m.pdf")[0], 3)
        rc, _, err = run("pdf_merge.py", a, b, "--bookmarks", "--accept-form-loss",
                         "-o", self.d / "m.pdf")
        self.assertEqual(rc, 0, err)
        found, r = self.files(self.d / "m.pdf")
        self.assertEqual(found, {"a.txt": b"AAA", "b.txt": b"BBB", "a-2.txt": b"other"})
        self.assertIn("Chapter", str(r.outline))
        self.assertEqual(run("pdf_split.py", a, "--pages", "1", "-o", self.d / "p.pdf")[0], 3)
        self.assertFalse((self.d / "p.pdf").exists())
        rc, out, err = run("pdf_split.py", a, "--pages", "1", "--accept-form-loss",
                           "-o", self.d / "p.pdf")
        self.assertTrue(json.loads(out)["bookmarks_left_out"])
        self.assertEqual(json.loads(out)["attachments_left_out"], ["a.txt", "b.txt"])
        self.assertIn("attached files", err)
        self.assertNotIn(b"AAA", (self.d / "p.pdf").read_bytes())

    def test_same_page_twice_turns_once_each(self):
        from pypdf import PdfReader
        a = self.make()
        self.assertEqual(run("pdf_split.py", a, "--pages", "1,1", "--rotate", "90", "-o", self.d / "r.pdf")[0], 0)
        self.assertEqual([p.rotation for p in PdfReader(self.d / "r.pdf").pages], [90, 90])

    def long_form(self, size=10, high=90, flags=1 << 12, maxlen=None):
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import NameObject, NumberObject, TextStringObject
        (self.d / "form.pdf").unlink(missing_ok=True)
        w = PdfWriter(clone_from=PdfReader(self.form()))
        for ref in w.pages[0]["/Annots"]:
            box = ref.get_object()
            if box.get("/T") == "surname":
                box[NameObject("/Ff")] = NumberObject(flags)
                box[NameObject("/DA")] = TextStringObject(f"/Helv {size} Tf 0 g")
                box["/Rect"][1] = type(box["/Rect"][1])(float(box["/Rect"][3]) - high)
                box["/Rect"][2] = type(box["/Rect"][2])(float(box["/Rect"][0]) + 250)
                if maxlen:
                    box[NameObject("/MaxLen")] = NumberObject(maxlen)
        w.write(self.d / "long-form.pdf")
        return self.d / "long-form.pdf"

    def flat(self, form, value, *extra):
        out = self.d / "flat.pdf"
        out.unlink(missing_ok=True)
        rc, said, err = run("pdf_fill_form.py", form, "--fields-json", self.j({"surname": value}),
                            "-o", out, *(extra or ("--flatten",)))
        return rc, said, err, out

    def test_long_answer_wraps_shrinks_or_stops(self):
        words = " ".join(f"word{i}" for i in range(40))
        rc, said, err, out = self.flat(self.long_form(), words)
        self.assertEqual(rc, 0, err)
        shown = self.text(out)[0].split()
        self.assertEqual([w for w in shown if w.startswith("word")], words.split())
        self.assert_inside(out, 160, 410)
        rc, said, err, out = self.flat(self.long_form(), " ".join(f"word{i}" for i in range(110)))
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(said)["smaller_letters"], ["surname"])
        self.assertIn("word109", self.text(out)[0])
        rc, _, err, out = self.flat(self.long_form(), "word " * 900)
        self.assertEqual(rc, 3, err)
        self.assertFalse(out.exists())

    def test_built_form_has_no_hidden_limit(self):
        spec = self.d / "m.json"
        spec.write_text(json.dumps({"title": "F", "fields": [
            {"name": "surname", "type": "text", "label": "Notes", "label_box": [72, 700, 150, 714],
             "entry_box": [160, 600, 410, 716], "multiline": True}]}))
        self.assertEqual(run("pdf_make_form.py", spec, "-o", self.d / "m.pdf")[0], 0)
        words = " ".join(f"word{i}" for i in range(60))
        rc, _, err, out = self.flat(self.d / "m.pdf", words)
        self.assertEqual(rc, 0, err)
        self.assertIn("word59", self.text(out)[0])
        self.assert_inside(out, 160, 410)

    def assert_inside(self, path, left, right):
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            for w in pdf.pages[0].extract_words():
                if w["text"].startswith("word"):
                    self.assertGreaterEqual(w["x0"], left)
                    self.assertLessEqual(w["x1"], right)

    def test_other_alphabets_in_a_form(self):
        rc, _, err, out = self.flat(self.long_form(flags=0, high=20), "Иван Żak Ωmega")
        self.assertEqual(rc, 0, err)
        self.assertIn("Иван Żak Ωmega", self.text(out)[0])
        rc, _, err, out = self.flat(self.long_form(flags=0, high=20), "Иван 日本")
        self.assertEqual(rc, 4)
        self.assertFalse(out.exists())
        from pypdf import PdfReader
        rc, _, err, out = self.flat(self.long_form(flags=0, high=20), "Żak", "--skip-missing")
        self.assertEqual(rc, 0, err)
        self.assertEqual(PdfReader(out).get_fields()["surname"]["/V"], "Żak")
        self.assertEqual(str(PdfReader(out).trailer["/Root"]["/AcroForm"]["/NeedAppearances"]), "False")

    def test_character_limit(self):
        form = self.long_form(flags=0, high=20, maxlen=5)
        self.assertEqual(self.flat(form, "12345")[0], 0)
        rc, _, err, out = self.flat(form, "1234567")
        self.assertEqual(rc, 4)
        self.assertIn("allows 5", err)
        self.assertFalse(out.exists())

    def test_owner_who_allows_editing(self):
        from pypdf.constants import UserAccessPermissions as U
        plain = self.make()
        for allow, want in ((U.all(), 0), (U.MODIFY | U.PRINT, 0), (U.PRINT, 3)):
            a = self.lock(plain, "", "boss", permissions_flag=allow)
            rc, _, err = run("pdf_stamp.py", a, "--text", "X", "--x", 9, "--y", 9, "--overwrite",
                             "-o", self.d / "x.pdf")
            self.assertEqual(rc, want, err)


for _name in [n for n in dir(_Base) if n.startswith("test_")]:   # those run in test_pdf.py
    setattr(Kept, _name, None)
del _Base

if __name__ == "__main__":
    unittest.main()
