#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Build a deck from a .pptx template (brand deck) and fill placeholders.

Two modes:
  1) Token fill (default): open TEMPLATE, replace every {{token}} across
     slides, tables, and notes using --values JSON ({"token": "value"}),
     save to OUTPUT. Formatting of the token's run is preserved.
  2) --add-slides SPEC.json: additionally append slides built from the
     template's own layouts (referenced by layout name or index), so new
     slides inherit the brand master. Spec:
     {"slides": [{"layout": "Title and Content", "title": "New",
                  "bullets": ["a", {"text": "b", "level": 1}],
                  "notes": "presenter text"}]}
"""
import argparse
import io
import json
import re
import sys

from pptx import Presentation
from _safe import add_overwrite_flag, guard_output, scan_text, stop

TOKEN_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")     # also {{Client Name}}, {{prénom}}


def fill_tokens(prs, values):
    from pptx_edit import replace_text  # same scripts/ directory
    bad = [k for k, v in values.items() if v is None or isinstance(v, (dict, list))]
    if bad:
        stop(f"these values are empty or not plain text: {', '.join(bad)}. Nothing written")
    total = 0
    for spelling, token in sorted(find_tokens(prs)):
        if token in values:
            total += replace_text(prs, spelling, str(values[token]))
    return total


def find_tokens(prs):
    """{("{{ name }}", "name"), ...} for every token still in the deck."""
    from pptx_edit import iter_text_frames
    return {(m.group(0), m.group(1)) for slide in prs.slides
            for tf in iter_text_frames(slide) for p in tf.paragraphs
            for m in TOKEN_RE.finditer("".join(r.text for r in p.runs))}


def find_layout(prs, ref):
    if isinstance(ref, int):
        return prs.slide_layouts[ref]
    for layout in prs.slide_layouts:
        if layout.name == ref:
            return layout
    raise SystemExit(f"layout {ref!r} not found; available: "
                     f"{[la.name for la in prs.slide_layouts]}")


def add_slides(prs, spec):
    from pptx_create import add_bullets, set_slide_title
    for slide_spec in spec.get("slides", []):
        layout = find_layout(prs, slide_spec.get("layout", 1))
        slide = prs.slides.add_slide(layout)
        if slide_spec.get("title") is not None:
            set_slide_title(slide, slide_spec["title"], prs.slide_width)
        if slide_spec.get("bullets"):
            body = next((ph for ph in slide.placeholders
                         if ph.placeholder_format.idx != 0), None)
            if body is not None:
                add_bullets(body.text_frame, slide_spec["bullets"])
        if slide_spec.get("notes"):
            slide.notes_slide.notes_text_frame.text = slide_spec["notes"]


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Fill {{tokens}} in a .pptx template and optionally "
                    "append slides using the template's own layouts.",
        epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("template", help="path to the template .pptx")
    parser.add_argument("output", help="output .pptx path")
    parser.add_argument("--values", metavar="JSON",
                        help="JSON file mapping token -> replacement value")
    parser.add_argument("--add-slides", metavar="SPEC_JSON",
                        help="JSON spec of slides to append")
    parser.add_argument("--strict", action="store_true",
                        help="write nothing when a token has no value")
    add_overwrite_flag(parser)
    args = parser.parse_args(argv)
    guard_output(args.template, args.output, args.overwrite)

    prs = Presentation(args.template)
    filled = 0
    if args.values:
        with open(args.values, encoding="utf-8") as fh:
            filled = fill_tokens(prs, json.load(fh))
    if args.add_slides:
        with open(args.add_slides, encoding="utf-8") as fh:
            add_slides(prs, json.load(fh))
    out, unfilled = io.BytesIO(), set()
    prs.save(out)            # look in the whole file: charts, notes and layouts too
    scan_text(out, lambda s: len(unfilled.update(TOKEN_RE.findall(s)) or ()))
    unfilled = sorted(unfilled)
    if unfilled and args.strict:
        print(json.dumps({"ok": False, "error": "tokens without a value; nothing written",
                          "unfilled_tokens": unfilled}, ensure_ascii=False))
        return 1
    with open(args.output, "wb") as fh:
        fh.write(out.getvalue())
    print(json.dumps({"ok": True, "output": args.output,
                      "tokens_filled": filled, "unfilled_tokens": unfilled},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
