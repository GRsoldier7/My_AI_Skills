"""Pages that share one content object: a stamp on one page must not show on the other,
and blank pages with an empty content entry must not stop the script.
Tests on made-up files. Run from the skill folder:
   "$PY" -B -m unittest discover -s tests"""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject, NameObject,
                           NullObject)

S = Path(__file__).resolve().parent.parent / "scripts"


def run(name, *args):
    p = subprocess.run([sys.executable, "-B", str(S / name), *map(str, args)], capture_output=True,
                       text=True, timeout=60,
                       env={**os.environ, "PYTHONWARNINGS": "always::DeprecationWarning"})
    return p.returncode, p.stdout, p.stderr


def shared_pdf(kind, out):
    """Two pages with the same text: one shared stream, one shared list, or a list on
    page 1 whose stream is also page 2's."""
    writer = PdfWriter()
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    res = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 20 Tf 50 700 Td (SHAREDBODY) Tj ET")
    first = writer.add_blank_page(595, 842)
    first[NameObject("/Resources")] = res
    first.replace_contents(stream if kind == "stream" else ArrayObject([stream]))
    second = writer.add_blank_page(595, 842)
    second[NameObject("/Resources")] = res
    shared = first.raw_get("/Contents")
    second[NameObject("/Contents")] = shared.get_object()[0] if kind == "mixed" else shared
    with open(out, "wb") as fh:
        writer.write(fh)


class SharedContent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("PDF_TEST_DIR"))
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def stamp(self, src, pages):
        out = self.d / f"out_{pages}_{src.name}"
        rc, _, err = run("pdf_stamp.py", src, "-o", out, "--text", "ONLYMARK",
                         "--x", 200, "--y", 400, "--pages", pages)
        self.assertEqual(rc, 0, err)
        self.assertNotIn("Deprecat", err)
        return [page.extract_text() for page in PdfReader(str(out)).pages]

    def test_stamp_stays_on_its_own_page(self):
        for kind in ("stream", "array", "mixed"):
            src = self.d / f"shared_{kind}.pdf"
            shared_pdf(kind, src)
            for pages, marks in (("1", [1, 0]), ("2", [0, 1]), ("1-2", [1, 1])):
                with self.subTest(kind=kind, pages=pages):
                    texts = self.stamp(src, pages)
                    self.assertEqual([t.count("ONLYMARK") for t in texts], marks)
                    self.assertEqual([t.count("SHAREDBODY") for t in texts], [1, 1])

    def test_blank_pages_with_one_empty_entry(self):
        writer = PdfWriter()
        null = writer._add_object(NullObject())
        for _ in range(2):
            writer.add_blank_page(595, 842)[NameObject("/Contents")] = null
        src = self.d / "shared_null.pdf"
        with open(src, "wb") as fh:
            writer.write(fh)
        for pages, marks in (("1", [1, 0]), ("1-2", [1, 1])):
            with self.subTest(pages=pages):
                texts = self.stamp(src, pages)
                self.assertEqual([t.count("ONLYMARK") for t in texts], marks)

    def test_merge_with_bookmarks_is_quiet(self):
        a, b, out = self.d / "a.pdf", self.d / "b.pdf", self.d / "merged.pdf"
        shared_pdf("stream", a)
        shared_pdf("array", b)
        rc, _, err = run("pdf_merge.py", a, b, "-o", out, "--bookmarks")
        self.assertEqual(rc, 0, err)
        self.assertNotIn("Deprecat", err)
        self.assertEqual(len(PdfReader(str(out)).pages), 4)


if __name__ == "__main__":
    unittest.main()
