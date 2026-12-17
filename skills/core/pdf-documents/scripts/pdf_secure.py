#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Lock a PDF with a password (AES-256), or remove a password you know.

Passwords come from a file (first line), never from the command line, because
command lines end up in logs. Limits such as "no printing" are only a request
to the viewer; only the password needed to open the file protects the content.
"""
from __future__ import annotations

import argparse
import json
import sys

from _pdfsafe import (add_overwrite_flag, add_password_flag, add_signature_flag,
                      guard_output, guard_signed, open_pdf, read_password, stop,
                      utf8_stdio, whole_copy, write_pdf)


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="Lock or unlock a PDF (AES-256).")
    parser.add_argument("pdf", help="Input PDF path")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--encrypt", action="store_true", help="Lock the PDF")
    mode.add_argument("--decrypt", action="store_true", help="Remove a known password")
    add_password_flag(parser, text="opening the file")
    add_password_flag(parser, "--owner-password-file",
                      "changing the file (only with --encrypt; default: the same)")
    add_overwrite_flag(parser)
    add_signature_flag(parser)
    args = parser.parse_args()
    guard_output(args.output, args.overwrite,
                 [args.pdf, args.password_file, args.owner_password_file])
    password = read_password(args.password_file)
    if not password:
        stop("give the password with --password-file")
    if args.encrypt:
        reader = open_pdf(args.pdf)
        if reader.is_encrypted:
            stop("the input is already locked; unlock it first", 3)
        guard_signed(reader, args.pdf, args.accept_signature_loss)
        writer = whole_copy(reader)
        writer.encrypt(user_password=password,
                       owner_password=read_password(args.owner_password_file, env="") or password,
                       algorithm="AES-256")
        action = "encrypted"
    else:
        reader = open_pdf(args.pdf, password, need="change")
        if not reader.is_encrypted:
            stop("the input has no password", 3)
        guard_signed(reader, args.pdf, args.accept_signature_loss)
        writer = whole_copy(reader)
        action = "decrypted"
    write_pdf(writer, args.output, [reader], keep_lock=False)
    print(json.dumps({"output": args.output, "action": action,
                      "page_count": len(reader.pages)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
