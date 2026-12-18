#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Fill {{placeholder}} tokens in a .docx from a JSON mapping.

Tokens are replaced everywhere: body, tables, content controls, text boxes,
headers, footers and notes. Charts and file properties are only checked. Run formatting is preserved; tokens split
across runs are handled.

Usage:
  docx_template.py template.docx values.json output.docx
  docx_template.py template.docx values.json output.docx --strict

values.json: {"name": "Ada", "date": "2026-01-01"}  fills {{name}}, {{date}}.
With --strict, exits 1 and writes nothing if any {{token}} remains unfilled.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys

from docx import Document
from _safe import add_overwrite_flag, guard_output, scan_text, stop

from docx_common import in_fallback, iter_p, p_text, replace_in_p, save

TOKEN_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")     # also {{Client Name}}, {{prénom}}


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Fill {{token}} placeholders in a .docx from JSON.")
    ap.add_argument("template", help="input .docx with {{tokens}}")
    ap.add_argument("values", help="JSON file of token -> value")
    ap.add_argument("output", help="output .docx path")
    ap.add_argument("--strict", action="store_true",
                    help="fail if any token remains unfilled")
    add_overwrite_flag(ap)
    args = ap.parse_args()
    guard_output(args.template, args.output, args.overwrite)

    with open(args.values, encoding="utf-8") as f:
        values = json.load(f)

    bad = [k for k, v in values.items() if v is None or isinstance(v, (dict, list))]
    if bad:
        stop(f"these values are empty or not plain text: {', '.join(bad)}. Nothing written")

    doc = Document(args.template)
    filled = {}
    for p in list(iter_p(doc, fallback=True)):
        for m in {t.group(0): t.group(1) for t in TOKEN_RE.finditer(p_text(p))}.items():
            spelling, token = m          # "{{ name }}" and "{{name}}" both count
            if token in values:
                n = replace_in_p(p, spelling, str(values[token]))
                filled[token] = filled.get(token, 0) + (0 if in_fallback(p) else n)

    out = io.BytesIO()
    save(doc, out)
    remaining = set()
    scan_text(out, lambda s: len(remaining.update(TOKEN_RE.findall(s)) or ()))
    remaining = sorted(remaining)
    if not (args.strict and remaining):
        with open(args.output, "wb") as fh:
            fh.write(out.getvalue())
    result = {"ok": True, "output": args.output, "filled": filled,
              "unfilled_tokens": remaining}
    if args.strict and remaining:
        result.update(ok=False, output=None, error="tokens still open; nothing written")
        print(json.dumps(result, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
