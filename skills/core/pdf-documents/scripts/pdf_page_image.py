#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Export PDF pages as PNG images at a chosen DPI.

Use it to look at a finished file, and to read scanned pages by eye
(references/scanned-pages.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from _pdfsafe import (add_overwrite_flag, add_password_flag, guard_output, open_pdf,
                      read_password, stop, utf8_stdio)


def parse_pages(spec: str, page_count: int) -> list[int]:
    """'1-3,5,9-' (1-based, inclusive) -> sorted page list."""
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, _, end_s = part.partition("-")
            start = int(start_s) if start_s else 1
            end = int(end_s) if end_s else page_count
            pages.update(range(start, end + 1))
        else:
            pages.add(int(part))
    bad = [p for p in pages if not 1 <= p <= page_count]
    if bad:
        raise ValueError(f"pages out of range 1-{page_count}: {sorted(bad)}")
    return sorted(pages)


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="Export PDF pages as PNG images.")
    parser.add_argument("pdf", help="Input PDF path")
    parser.add_argument("--pages", default="1-", help="1-based ranges, e.g. '1-3,5' (default: all)")
    parser.add_argument("--dpi", type=int, default=150, help="Render DPI (default 150)")
    parser.add_argument("--out-dir", required=True, help="Directory for PNG files")
    parser.add_argument("--prefix", default="page", help="Output filename prefix (default 'page')")
    add_password_flag(parser)
    add_overwrite_flag(parser)
    args = parser.parse_args()

    import _raster

    password = read_password(args.password_file)
    reader = open_pdf(args.pdf, password)
    page_count = len(reader.pages)

    try:
        pages = parse_pages(args.pages, page_count)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 4

    out_dir = Path(args.out_dir)
    if any(c in args.prefix for c in "/\\:"):
        stop("--prefix is only the start of a file name; use --out-dir for the folder")
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = [(n, out_dir / f"{args.prefix}{n:03d}.png") for n in pages]
    for _, out_path in targets:          # all names first, so a stop leaves no half set
        guard_output(out_path, args.overwrite)
    files = []
    for pageno, out_path in targets:
        _raster.rasterize_page(args.pdf, pageno, dpi=args.dpi, password=password).save(out_path)
        files.append(str(out_path))
    json.dump({"rendered": True, "dpi": args.dpi, "page_count": page_count,
               "files": files}, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
