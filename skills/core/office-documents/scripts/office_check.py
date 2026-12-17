#!/usr/bin/env python3
# MIT License. Added for this team; not part of the upstream skill.
"""Look for the mistakes a reader would notice first in a .docx, .pptx or .xlsx.

Usage: office_check.py FILE        exit 0 = nothing found, 1 = problems

All types : leftover {{tokens}}, filler text (lorem ipsum, TBD, [insert ...])
.pptx     : boxes past the slide edge, boxes over each other, text that looks
            too long for its box (an estimate), empty placeholders, tiny text
.xlsx     : error values, formulas that point at a missing sheet or an empty
            cell, formulas without a saved result, numbers stored as text
.docx     : empty headings, skipped heading levels, tables with no header text

It reads the file only. It does not draw the page: a clean result does not
replace opening the file in Word, PowerPoint or Excel.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

import _safe  # noqa: F401  (one-line errors)

TOKEN = re.compile(r"\{\{[^{}]{1,60}\}\}")
FILLER = re.compile(r"lorem ipsum|\bTBD\b|\bTODO\b|\bXX+\b|\[(insert|your|company|name|date)\b[^\]]*\]", re.I)
REF = re.compile(r"(?<![\w$.:!'\]])(?:(?:'((?:[^']|'')+)'|([^\W\d][\w.]*))!)?"
                 r"\$?([A-Z]{1,3})\$?([1-9]\d{0,6})(?![\w(:!])")


def text_problems(where, text):
    out = [f"{where}: unfilled token {t}" for t in sorted(set(TOKEN.findall(text)))]
    if m := FILLER.search(text):
        out.append(f"{where}: filler text {m.group(0)!r}")
    return out


def check_docx(path):
    from docx import Document
    from docx_common import iter_p, p_text
    doc, found, level = Document(path), [], 0
    for text in map(p_text, iter_p(doc)):
        found += text_problems(f"text {text[:40]!r}", text)
    for para in doc.paragraphs:
        m = re.fullmatch(r"Heading (\d)", para.style.name)
        if not m:
            continue
        if not para.text.strip():
            found.append("empty heading")
        if int(m.group(1)) > level + 1:
            found.append(f"heading {para.text[:40]!r} jumps from level {level} to {m.group(1)}")
        level = int(m.group(1))
    for n, table in enumerate(doc.tables, 1):
        if not len(table.rows):
            found.append(f"table {n}: has no rows; Word may refuse the file")
        elif not any(c.text.strip() for c in table.rows[0].cells):
            found.append(f"table {n}: first row is empty")
    return found


def _lines(text, width_pt, size):
    """Wrapped line count for an average glyph of half the font size."""
    per_line = max(1, int(width_pt / (size * 0.5)))
    return sum(max(1, -(-len(part) // per_line)) for part in (text or " ").split("\n"))


def check_pptx(path):
    from pptx import Presentation
    from pptx_edit import iter_shapes, iter_text_frames
    prs, found = Presentation(path), []
    for n, slide in enumerate(prs.slides, 1):
        where = f"slide {n}"
        for tf in iter_text_frames(slide):
            found += text_problems(where, tf.text)
        boxes = []
        for shape in slide.shapes:  # groups count as one box
            if None in (shape.left, shape.top, shape.width, shape.height):
                continue
            left, top = shape.left, shape.top
            right, bottom = left + shape.width, top + shape.height
            slack = 12700
            if left < -slack or top < -slack or right > prs.slide_width + slack \
                    or bottom > prs.slide_height + slack:
                found.append(f"{where}: {shape.name!r} goes past the slide edge")
            has_text = shape.has_text_frame and shape.text_frame.text.strip()
            if shape.is_placeholder and shape.has_text_frame and not has_text:
                if shape.placeholder_format.type in (13, 15, 16):  # number, footer, date
                    continue
                found.append(f"{where}: {shape.name!r} is an empty placeholder")
                continue
            if has_text or not shape.has_text_frame:
                boxes.append((shape, left, top, right, bottom))
        for i, (a, al, at, ar, ab) in enumerate(boxes):
            for b, bl, bt, br, bb in boxes[i + 1:]:
                wide, high = min(ar, br) - max(al, bl), min(ab, bb) - max(at, bt)
                inside = (al <= bl and at <= bt and ar >= br and ab >= bb) or \
                         (bl <= al and bt <= at and br >= ar and bb >= ab)
                both_text = all(s.has_text_frame and s.text_frame.text.strip() for s in (a, b))
                if wide > 91440 and high > 91440 and (both_text or not inside):
                    found.append(f"{where}: {a.name!r} and {b.name!r} overlap")
        for shape in iter_shapes(slide.shapes):
            if not shape.has_text_frame or not shape.text_frame.text.strip() or not shape.width:
                continue
            need = 0.0
            title = shape.is_placeholder and shape.placeholder_format.type in (1, 3)
            for para in shape.text_frame.paragraphs:
                sizes = [r.font.size.pt for r in para.runs if r.font.size]
                if sizes and min(sizes) < 12:
                    found.append(f"{where}: {min(sizes):g} pt text in {shape.name!r}")
                size = max(sizes) if sizes else 44 if title else 28 if shape.is_placeholder else 18
                need += _lines(para.text, shape.width / 12700 - 14.4, size) * size * 1.2
            if need > (shape.height or 0) / 12700 * 1.05:
                found.append(f"{where}: text in {shape.name!r} looks too long for its box (estimate)")
    return found


def check_xlsx(path):
    from openpyxl import load_workbook
    from _xlrefs import PREFIX
    formulas, values, found = load_workbook(path), load_workbook(path, data_only=True), []
    names = {ws.title: ws for ws in formulas.worksheets}
    known = {title.casefold() for title in formulas.sheetnames}
    unsaved = 0
    for ws in formulas.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                where, value = f"{ws.title}!{cell.coordinate}", cell.value
                if cell.data_type == "e":
                    found.append(f"{where}: error value {value}")
                if not isinstance(value, str):
                    continue
                if cell.data_type != "f":
                    found += text_problems(where, value)
                    if re.fullmatch(r"-?[1-9]\d{0,14}(\.\d+)?", value) and cell.number_format != "@":
                        found.append(f"{where}: number stored as text ({value})")
                    continue
                shown = values[ws.title][cell.coordinate].value
                if shown is None:
                    unsaved += 1
                elif isinstance(shown, str) and shown.startswith("#"):
                    found.append(f"{where}: formula shows {shown}")
                if "#REF!" in value:
                    found.append(f"{where}: formula contains #REF!")
                bare = re.sub(r'"[^"]*"', '""', value)
                for m in PREFIX.finditer(bare):
                    sheet = (m.group("quoted") or m.group("plain")).replace("''", "'")
                    if "[" not in sheet and ":" not in sheet and sheet.casefold() not in known:
                        found.append(f"{where}: formula points at missing sheet {sheet!r}")
                for quoted, plain, col, num in REF.findall(bare):
                    sheet = quoted.replace("''", "'") or plain or ws.title
                    if sheet not in names:
                        continue
                    if names[sheet][f"{col}{num}"].value is None:
                        found.append(f"{where}: formula points at empty cell {sheet}!{col}{num}")
    if unsaved:
        found.append(f"{unsaved} formulas have no saved result: previews and phone viewers may show "
                     "blanks or 0 until the file is opened and saved in Excel")
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    path = ap.parse_args(argv).file
    kind = path.lower().rsplit(".", 1)[-1]
    checks = {"docx": check_docx, "pptx": check_pptx, "xlsx": check_xlsx, "xlsm": check_xlsx}
    if kind not in checks:
        ap.error("use a .docx, .pptx or .xlsx file")
    found = list(dict.fromkeys(checks[kind](path)))
    print(json.dumps({"ok": not found, "file": path, "problems": found[:100],
                      "more": max(0, len(found) - 100)}, ensure_ascii=False, indent=1))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
