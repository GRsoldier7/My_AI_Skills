#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Create a fillable AcroForm PDF from a JSON spec (reportlab canvas.acroForm).

Spec format (UTF-8 JSON; coordinates in PDF points, origin bottom-left):
{
  "title": "Example Intake Form",
  "page_size": "letter",              // or "A4" or [width, height]
  "page_count": 1,
  "fields": [
    {"name": "surname", "type": "text", "page": 1,
     "label": "Surname", "label_box": [72, 700, 150, 714],
     "entry_box": [160, 696, 400, 716], "value": "", "tooltip": "Family name"},
                                        // text only: "multiline": true, "max_length": 40
    {"name": "agree", "type": "checkbox", "page": 1,
     "label": "I agree", "label_box": [72, 660, 150, 674],
     "entry_box": [160, 658, 176, 674], "checked": false},
    {"name": "color", "type": "radio", "page": 1,
     "label": "Color", "label_box": [72, 620, 150, 634],
     "entry_box": [160, 616, 400, 636], "options": ["red", "blue"],
     "value": "red"},
    {"name": "size", "type": "dropdown", "page": 1,
     "label": "Size", "label_box": [72, 580, 150, 594],
     "entry_box": [160, 576, 300, 596], "options": ["small", "large"],
     "value": "small"}
  ]
}
The same spec (label_box/entry_box/page) is what pdf_form_layout.py validates,
so lint the layout first, then build.
"""
from __future__ import annotations

import argparse
import json
import sys

from _pdfsafe import add_overwrite_flag, fonts_for, guard_output, load_json, utf8_stdio


def _page_size(spec: dict):
    from reportlab.lib.pagesizes import A4, letter
    ps = spec.get("page_size", "letter")
    if isinstance(ps, (list, tuple)) and len(ps) == 2:
        return float(ps[0]), float(ps[1])
    return A4 if str(ps).lower() == "a4" else letter


def build_form(spec: dict, out_path: str) -> int:
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas

    width, height = _page_size(spec)
    page_count = int(spec.get("page_count", 1))
    fields = spec.get("fields", [])
    by_page: dict[int, list[dict]] = {}
    for f in fields:
        by_page.setdefault(int(f.get("page", 1)), []).append(f)
    page_count = max([page_count, *by_page.keys()]) if by_page else page_count

    c = canvas.Canvas(out_path, pagesize=(width, height))
    if spec.get("title"):
        c.setTitle(str(spec["title"]))
    if spec.get("author"):
        c.setAuthor(str(spec["author"]))
    form = c.acroForm
    created = []

    for pageno in range(1, page_count + 1):
        for f in by_page.get(pageno, []):
            name = f["name"]
            ftype = f.get("type", "text")
            ex0, ey0, ex1, ey1 = (float(v) for v in f["entry_box"])
            ew, eh = ex1 - ex0, ey1 - ey0
            if f.get("label"):
                lx, ly = (float(f["label_box"][0]), float(f["label_box"][1])) \
                    if f.get("label_box") else (ex0 - 90, ey0 + 4)
                c.setFont(fonts_for(str(f["label"]))[0], float(f.get("label_size", 10)))
                c.setFillColor(colors.black)
                c.drawString(lx, ly + 2, str(f["label"]))
            tooltip = f.get("tooltip", "")
            if ftype == "text":
                form.textfield(name=name, x=ex0, y=ey0, width=ew, height=eh,
                               value=str(f.get("value", "")), tooltip=tooltip,
                               borderWidth=0.5, forceBorder=True,
                               maxlen=f.get("max_length"),
                               fieldFlags="multiline" if f.get("multiline") else "")
            elif ftype == "checkbox":
                size = min(ew, eh)
                form.checkbox(name=name, x=ex0, y=ey0, size=size,
                              checked=bool(f.get("checked", False)),
                              buttonStyle="check", tooltip=tooltip,
                              borderWidth=0.5, forceBorder=False)
            elif ftype == "radio":
                options = f.get("options", [])
                if not options:
                    print(f"Warning: radio {name!r} has no options, skipped", file=sys.stderr)
                    continue
                size = min(eh, ew / max(len(options), 1) * 0.5, 16)
                slot = ew / len(options)
                sel = f.get("value")
                c.setFont(fonts_for("".join(map(str, options)))[0], 8)
                for i, opt in enumerate(options):
                    ox = ex0 + i * slot
                    form.radio(name=name, value=str(opt), x=ox, y=ey0, size=size,
                               selected=(str(opt) == str(sel)), buttonStyle="circle",
                               borderWidth=0.5, forceBorder=False)
                    c.drawString(ox + size + 2, ey0 + size / 3, str(opt))
            elif ftype == "dropdown":
                options = [str(o) for o in f.get("options", [])]
                value = str(f.get("value", options[0] if options else ""))
                form.choice(name=name, x=ex0, y=ey0, width=ew, height=eh,
                            options=options, value=value, tooltip=tooltip,
                            borderWidth=0.5, forceBorder=True)
            else:
                print(f"Warning: unknown field type {ftype!r} for {name!r}, skipped",
                      file=sys.stderr)
                continue
            created.append({"name": name, "type": ftype, "page": pageno})
        c.showPage()
    c.save()
    print(json.dumps({"output": out_path, "pages": page_count, "fields": created},
                     ensure_ascii=False))
    return 0


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Create a fillable AcroForm PDF from a JSON spec (reportlab).")
    parser.add_argument("spec", help="Path to UTF-8 JSON form spec")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    add_overwrite_flag(parser)
    args = parser.parse_args()
    guard_output(args.output, args.overwrite, [args.spec])
    spec = load_json(args.spec)
    return build_form(spec, args.output)


if __name__ == "__main__":
    sys.exit(main())
