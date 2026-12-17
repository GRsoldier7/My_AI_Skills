#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Read a PDF: per-page text, tables, metadata, or form fields. JSON to stdout."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

from _pdfsafe import (SETUP, add_overwrite_flag, add_password_flag, guard_output,
                      open_pdf, read_password, signature_count, stop, utf8_stdio)


def _need(module: str, package: str):
    try:
        return __import__(module)
    except ImportError:
        stop(SETUP, 2)


def read_text(path: str, password: str | None, layout: bool = False) -> dict:
    pdfplumber = _need("pdfplumber", "pdfplumber")
    pages = []
    with pdfplumber.open(path, password=password) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text(layout=layout) or "")
    out = {"page_count": len(pages), "pages": pages}
    empty = [n for n, text in enumerate(pages, start=1) if not text.strip()]
    if empty:
        out["pages_without_text"] = empty
        out["note"] = ("These pages gave no text. They can be scans or drawings: "
                       "see references/scanned-pages.md.")
    return out


def read_tables(path: str, password: str | None, csv_dir: str | None,
                overwrite: bool = False) -> dict:
    pdfplumber = _need("pdfplumber", "pdfplumber")
    result = []
    written = []
    with pdfplumber.open(path, password=password) as pdf:
        for pageno, page in enumerate(pdf.pages, start=1):
            for tidx, table in enumerate(page.extract_tables()):
                result.append({"page": pageno, "index": tidx, "rows": table})
                if csv_dir:
                    os.makedirs(csv_dir, exist_ok=True)
                    csv_path = os.path.join(csv_dir, f"page{pageno}_table{tidx}.csv")
                    guard_output(csv_path, overwrite)
                    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
                        csv.writer(fh).writerows([[c if c is not None else "" for c in row] for row in table])
                    written.append(csv_path)
    out = {"table_count": len(result), "tables": result}
    if not result:
        out["note"] = ("No table with drawn lines was found. A table without lines does not "
                       "count here: use --text --layout, which keeps the columns, and look "
                       "at the page.")
    if csv_dir:
        out["csv_files"] = written
    return out


def read_meta(path: str, password: str | None) -> dict:
    reader = open_pdf(path, password)
    encrypted = reader.is_encrypted
    meta = {}
    if reader.metadata:
        for key, value in reader.metadata.items():
            meta[str(key).lstrip("/")] = str(value)
    pages = []
    for idx, page in enumerate(reader.pages, start=1):
        box = page.mediabox
        pages.append({
            "page": idx,
            "width": float(box.width),
            "height": float(box.height),
            "rotation": page.rotation % 360,
            **({"shown_width": float(box.height), "shown_height": float(box.width)}
               if page.rotation % 180 else {}),
        })
    # scanned-page heuristic: no extractable text but page has images
    likely_scanned = []
    try:
        pdfplumber = _need("pdfplumber", "pdfplumber")
        with pdfplumber.open(path, password=password) as pdf:
            for pageno, page in enumerate(pdf.pages, start=1):
                text = (page.extract_text() or "").strip()
                if not text and page.images:
                    likely_scanned.append(pageno)
    except SystemExit:
        raise
    except Exception as exc:  # pragma: no cover - heuristic only
        print(f"Warning: scanned-page check failed: {exc}", file=sys.stderr)
        likely_scanned = None  # "not checked" must not look like "no scans"
    out = {
        "encrypted": encrypted,
        "page_count": len(reader.pages),
        "metadata": meta,
        "pages": pages,
        "likely_scanned_pages": likely_scanned,
    }
    if likely_scanned:
        out["note"] = ("Image-only pages detected: no text layer to extract. "
                       "Draw the pages and read the pictures: references/scanned-pages.md.")
    return out


FIELD_TYPES = {"/Tx": "text", "/Btn": "button", "/Ch": "choice", "/Sig": "signature"}


def read_fields(path: str, password: str | None) -> dict:
    reader = open_pdf(path, password)
    fields = reader.get_fields() or {}
    out = {}
    for name, field in fields.items():
        ftype = FIELD_TYPES.get(str(field.get("/FT")), str(field.get("/FT")))
        value = field.get("/V")
        states = field.get("/_States_")
        entry = {"type": ftype, "value": None if value is None else str(value)}
        if states:
            entry["options"] = [str(s) for s in states]
        if int(field.get("/Ff", 0) or 0) & 2:
            entry["required"] = True
        if int(field.get("/Ff", 0) or 0) & 1:
            entry["read_only"] = True
        out[name] = entry
    form = reader.trailer["/Root"].get("/AcroForm")
    return {"field_count": len(out), "fields": out, "signatures": signature_count(reader),
            "xfa": form is not None and "/XFA" in form.get_object()}


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="Extract text, tables, metadata, or form fields from a PDF.")
    parser.add_argument("pdf", help="Input PDF path")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--text", action="store_true", help="Per-page text as JSON")
    mode.add_argument("--tables", action="store_true", help="Tables as JSON (optionally CSV via --csv-dir)")
    mode.add_argument("--meta", action="store_true", help="Metadata, page sizes, encrypted/scanned flags")
    mode.add_argument("--fields", action="store_true", help="AcroForm fields with types and values")
    parser.add_argument("--layout", action="store_true",
                        help="With --text: keep the columns by adding spaces")
    parser.add_argument("--csv-dir", help="Also write each table as a CSV file into this directory")
    add_password_flag(parser)
    add_overwrite_flag(parser)
    args = parser.parse_args()

    password = read_password(args.password_file)
    open_pdf(args.pdf, password)
    if args.text:
        result = read_text(args.pdf, password, args.layout)
    elif args.tables:
        result = read_tables(args.pdf, password, args.csv_dir, args.overwrite)
    elif args.meta:
        result = read_meta(args.pdf, password)
    else:
        result = read_fields(args.pdf, password)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
