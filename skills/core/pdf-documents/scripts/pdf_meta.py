#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Document metadata and file attachments for PDFs (pypdf).

Modes (one required):
  --set-meta            set metadata keys given via --title/--author/...
  --clear-meta          drop all document info metadata
  --attach FILE         embed a file attachment
  --list-attachments    list embedded attachment names
  --extract-attachments DIR  write all attachments into DIR

Metadata note: values are stored in the classic DocInfo dictionary
(Title/Author/Subject/Keywords). --set-meta leaves the second (XMP) copy alone;
--clear-meta removes both. Files already attached, comments, form fields and page text
stay as they are.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

from _pdfsafe import (add_overwrite_flag, add_password_flag, add_signature_flag, carry_info,
                      guard_output, guard_signed, open_pdf, read_password, stop,
                      utf8_stdio, whole_copy, write_pdf)
from pathlib import Path


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="Set/clear PDF metadata; manage attachments.")
    parser.add_argument("pdf", help="Input PDF path")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--set-meta", action="store_true", help="Set metadata fields")
    mode.add_argument("--clear-meta", action="store_true", help="Remove all DocInfo metadata")
    mode.add_argument("--attach", metavar="FILE", help="Embed FILE as an attachment")
    mode.add_argument("--list-attachments", action="store_true", help="List attachment names")
    mode.add_argument("--extract-attachments", metavar="DIR", help="Extract attachments into DIR")
    parser.add_argument("-o", "--output", help="Output PDF (required for write modes)")
    parser.add_argument("--title")
    parser.add_argument("--author")
    parser.add_argument("--subject")
    parser.add_argument("--keywords")
    add_password_flag(parser)
    add_overwrite_flag(parser)
    add_signature_flag(parser)
    args = parser.parse_args()

    from pypdf.generic import NameObject

    reader = open_pdf(args.pdf, read_password(args.password_file), need="change" if args.output else None)

    if args.list_attachments:
        names = list(reader.attachments.keys())
        json.dump({"attachment_count": len(names), "attachments": names}, sys.stdout,
                  ensure_ascii=False, indent=2)
        print()
        return 0

    if args.extract_attachments:
        out_dir = Path(args.extract_attachments)
        out_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for name, contents in reader.attachments.items():
            safe = re.sub(r"[^\w .()-]", "_", re.split(r"[\\/]", str(name))[-1]).strip(" .")
            safe = safe or "attachment.bin"
            for data in contents if isinstance(contents, list) else [contents]:
                stem, ext = os.path.splitext(safe)
                target, n = out_dir / safe, 1
                while target.exists():
                    n += 1
                    target = out_dir / f"{stem}-{n}{ext}"
                with open(target, "xb") as fh:
                    fh.write(bytes(data))
                written.append(str(target))
        json.dump({"extracted": written}, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0

    if not args.output:
        print("Error: -o/--output is required for write modes", file=sys.stderr)
        return 4

    guard_output(args.output, args.overwrite, [args.pdf, args.attach])
    guard_signed(reader, args.pdf, args.accept_signature_loss)
    writer = whole_copy(reader)
    if not args.clear_meta:
        carry_info(writer, reader)

    if args.set_meta:
        meta = {}
        for key, value in ((f"/{k.capitalize()}", getattr(args, k))
                           for k in ("title", "author", "subject", "keywords")):
            if value is not None:
                meta[key] = value
        if not meta:
            print("Error: --set-meta needs at least one of --title/--author/--subject/--keywords",
                  file=sys.stderr)
            return 4
        writer.add_metadata(meta)
        result = {"output": args.output, "set": {k.lstrip("/"): v for k, v in meta.items()}}
    elif args.clear_meta:
        writer.metadata = None
        writer._root_object.pop(NameObject("/Metadata"), None)  # the XMP copy
        writer.compress_identical_objects(remove_duplicates=False)  # really gone from the file
        result = {"output": args.output, "cleared": True}
    else:  # --attach
        attach_path = Path(args.attach)
        if not attach_path.is_file():
            stop(f"no such file: {args.attach}")
        if attach_path.name in reader.attachments:
            stop(f"the PDF already has an attachment named {attach_path.name}. "
                 "Rename your file first. Nothing was written.")
        writer.add_attachment(attach_path.name, attach_path.read_bytes())
        result = {"output": args.output, "attached": attach_path.name}

    write_pdf(writer, args.output, [reader], keep_info=False)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
