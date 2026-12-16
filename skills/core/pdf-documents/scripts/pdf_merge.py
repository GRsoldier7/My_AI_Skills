#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Merge multiple PDFs into one, optionally adding a bookmark per source file."""
from __future__ import annotations

import argparse
import json
import os
import sys

from _pdfsafe import (add_form_flag, add_overwrite_flag, add_password_flag,
                      add_signature_flag, answered_fields, carry_files, guard_output,
                      guard_signed, open_pdf, read_password, stop, utf8_stdio, write_pdf)


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="Merge PDFs (pypdf).")
    parser.add_argument("inputs", nargs="+", help="Input PDF paths, in order")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    parser.add_argument("--bookmarks", action="store_true",
                        help="Add a top-level bookmark per input file (its basename)")
    add_password_flag(parser, text="locked inputs")
    add_overwrite_flag(parser)
    add_signature_flag(parser)
    add_form_flag(parser)
    args = parser.parse_args()

    from pypdf import PdfWriter

    password = read_password(args.password_file)
    guard_output(args.output, args.overwrite, args.inputs)

    writer = PdfWriter()
    total, readers, names = 0, [], {}
    for path in args.inputs:
        reader = open_pdf(path, password, need="assemble")
        guard_signed(reader, path, args.accept_signature_loss)
        readers.append(reader)
        answers = answered_fields(reader)
        for name in reader.get_fields() or {}:
            other = names.setdefault(str(name).split(".")[0], (path, answers))
            if other[1] is not answers \
                    and (answers or other[1]) and not args.accept_form_loss:
                stop(f"{other[0]} and {path} both have a field {name!r}, so one file's answers "
                     "would be lost. Nothing was written. Run pdf_fill_form.py with --flatten "
                     "and an empty JSON file {} on each form first, or pass "
                     "--accept-form-loss.", 3)
        if reader.get_fields():
            print(f"Warning: {path} has form fields. They may stop working in the new file. "
                  "Flatten a filled form first.", file=sys.stderr)
        writer.append(reader, outline_item=os.path.splitext(os.path.basename(path))[0]
                      if args.bookmarks else None)
        total += len(reader.pages)
    carry_files(writer, readers)
    write_pdf(writer, args.output, readers)
    print(json.dumps({"output": args.output, "inputs": len(args.inputs), "page_count": total}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
