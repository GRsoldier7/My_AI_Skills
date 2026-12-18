#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Stamp/watermark every page of a PDF with page 1 of another PDF."""
from __future__ import annotations

import argparse
import json
import sys

from _pdfsafe import (add_overwrite_flag, add_password_flag, add_signature_flag,
                      guard_output, guard_signed, open_pdf, lay_on, own_pages,
                      read_password, stop,
                      utf8_stdio, whole_copy, write_pdf)


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Overlay (stamp) or underlay (watermark) a one-page PDF onto every page.")
    parser.add_argument("pdf", help="Input PDF path")
    parser.add_argument("--stamp", required=True, help="One-page PDF to apply (page 1 is used)")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    parser.add_argument("--under", action="store_true",
                        help="Place stamp under the page content (background watermark)")
    add_password_flag(parser)
    add_overwrite_flag(parser)
    add_signature_flag(parser)
    args = parser.parse_args()

    guard_output(args.output, args.overwrite, [args.pdf, args.stamp])
    reader = open_pdf(args.pdf, read_password(args.password_file), need="change")
    guard_signed(reader, args.pdf, args.accept_signature_loss)
    stamp_page = open_pdf(args.stamp, hint="Unlock the stamp file first with "
                          "pdf_secure.py --decrypt.").pages[0]

    writer = whole_copy(reader)
    own_pages(writer)
    for page in writer.pages:
        lay_on(page, stamp_page, over=not args.under)
    write_pdf(writer, args.output, [reader])
    print(json.dumps({"output": args.output, "page_count": len(writer.pages),
                      "mode": "under" if args.under else "over"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
