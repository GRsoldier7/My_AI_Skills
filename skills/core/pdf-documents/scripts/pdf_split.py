#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Extract page ranges from a PDF, optionally rotating and/or compressing pages."""
from __future__ import annotations

import argparse
import json
import sys

from _pdfsafe import (add_form_flag, add_overwrite_flag, add_password_flag,
                      add_signature_flag, answered_fields, attachments_of,
                      guard_output, guard_signed, open_pdf, read_password, stop,
                      utf8_stdio, write_pdf)


def parse_pages(spec: str, page_count: int) -> list[int]:
    """Parse a 1-based page spec like '1-3,5,9-' into 0-based indices."""
    indices: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, _, end_s = part.partition("-")
            start = int(start_s) if start_s else 1
            end = int(end_s) if end_s else page_count
        else:
            start = end = int(part)
        if start < 1 or end > page_count or start > end:
            raise ValueError(f"Page range {part!r} out of bounds (1-{page_count})")
        indices.extend(range(start - 1, end))
    return indices


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Split/extract pages from a PDF (pypdf). Pages are 1-based: '1-3,5,9-'.")
    parser.add_argument("pdf", help="Input PDF path")
    parser.add_argument("--pages", required=True, help="1-based page spec, e.g. '1-3,5,9-'")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    parser.add_argument("--rotate", type=int, default=0,
                        help="Rotate extracted pages clockwise (multiple of 90)")
    parser.add_argument("--compress", action="store_true",
                        help="Deflate content streams (modest savings; does not recompress images)")
    add_password_flag(parser)
    add_overwrite_flag(parser)
    add_signature_flag(parser)
    add_form_flag(parser)
    args = parser.parse_args()

    if args.rotate % 90 != 0:
        print("Error: --rotate must be a multiple of 90", file=sys.stderr)
        return 2

    from pypdf import PdfWriter

    guard_output(args.output, args.overwrite, [args.pdf])
    reader = open_pdf(args.pdf, read_password(args.password_file), need="assemble")
    guard_signed(reader, args.pdf, args.accept_signature_loss)
    try:
        indices = parse_pages(args.pages, len(reader.pages))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if not indices:
        stop("no pages selected")
    answers = answered_fields(reader)
    if answers and not args.accept_form_loss:
        stop(f"the form answers would be lost: {answers[:12]}. Nothing was written. Run "
             "pdf_fill_form.py with --flatten and an empty JSON file {} first, then split "
             "that file. Or pass --accept-form-loss.", 3)
    if reader.get_fields():
        print("Warning: this PDF has form fields. They may stop working in the new file. "
              "Flatten a filled form first.", file=sys.stderr)
    left = [name for name, _ in attachments_of(reader)]
    if left:
        print(f"Warning: the new file holds the pages only, not the attached files: {left}",
              file=sys.stderr)
    marks = bool(reader.outline)
    if marks:
        print("Warning: the bookmarks are not in the new file.", file=sys.stderr)
    writer = PdfWriter()
    for idx in indices:
        page = writer.add_page(reader.pages[idx])
        if args.rotate:
            page.rotate(args.rotate)
    if args.compress:
        for page in writer.pages:
            page.compress_content_streams()
    write_pdf(writer, args.output, [reader])
    print(json.dumps({"output": args.output, "page_count": len(indices), "rotated": args.rotate,
                      "attachments_left_out": left, "bookmarks_left_out": marks}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
