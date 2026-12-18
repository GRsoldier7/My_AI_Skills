#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Create a PDF from a JSON plan (reportlab).

Plan (UTF-8 JSON):
{
  "title": "Example Report",      // also the title shown by the viewer
  "author": "Example Company",
  "page_size": "letter",          // or "A4" (default: letter)
  "landscape": false,
  "page_numbers": true,           // "Page 1 of 3" at the bottom
  "header": "short line at the top of each page",
  "accent": "#1F4E79",            // heading and table header color
  "elements": [
    {"type": "heading", "text": "Section 1", "level": 1},          // 1 to 3
    {"type": "paragraph", "text": "Plain text. <, > and & are safe."},
    {"type": "paragraph", "runs": [{"text": "Bold", "bold": true},
        {"text": " and "}, {"text": "a link", "link": "https://example.com"}]},
    {"type": "bullets", "items": ["one", "two"]},
    {"type": "numbered", "items": ["first", "second"]},
    {"type": "table", "rows": [["Item", "Price"], ["Build", "$4,000"]],
     "header": true, "widths": [3, 1], "align": ["left", "right"]},
    {"type": "image", "path": "chart.png", "width": 400, "caption": "Figure 1"},
    {"type": "spacer", "height": 12},
    {"type": "pagebreak"}
  ]
}

Text is always plain text: markup inside it is printed, not followed. Pictures are
read from the folder of the plan; web addresses are refused. Widths are shares of
the page width for tables and points (1/72 inch) for pictures.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from xml.sax.saxutils import escape, quoteattr

from _pdfsafe import (SETUP, add_overwrite_flag, fonts_for, guard_output,
                      load_json, local_picture, stop, utf8_stdio)

KINDS = ("heading", "paragraph", "bullets", "numbered", "table", "image", "spacer",
         "pagebreak")


def every_text(value):
    if isinstance(value, dict):
        return "".join(every_text(v) for v in value.values())
    if isinstance(value, list):
        return "".join(every_text(v) for v in value)
    return value if isinstance(value, str) else ""


def safe(text):
    return escape("" if text is None else str(text)).replace("\n", "<br/>")


def marked(item):
    """Markup for an element or list item: plain text, or a list of runs."""
    runs = item.get("runs") if isinstance(item, dict) else None
    if runs is None:
        return safe(item.get("text", "") if isinstance(item, dict) else item)
    out = []
    for run in runs:
        text = safe(run.get("text", ""))
        if run.get("bold"):
            text = f"<b>{text}</b>"
        if run.get("italic"):
            text = f"<i>{text}</i>"
        link = run.get("link")
        if link:
            if not str(link).startswith(("https://", "http://", "mailto:")):
                stop(f"links must start with https://, http:// or mailto: ({link})")
            text = f'<link href={quoteattr(str(link))} color="#0B5394"><u>{text}</u></link>'
        out.append(text)
    return "".join(out)


def build(plan, out_path, base):
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        from reportlab.lib.pagesizes import A4, landscape, letter
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem,
                                        PageBreak, Paragraph, SimpleDocTemplate,
                                        Spacer, Table, TableStyle)
    except ImportError:
        stop(SETUP, 2)
    regular, bold, _ = fonts_for(every_text(plan))
    size = str(plan.get("page_size", "letter")).lower()
    if size not in ("letter", "a4"):
        stop(f"page_size must be letter or A4, not {size!r}")
    size = A4 if size == "a4" else letter
    if plan.get("landscape"):
        size = landscape(size)
    margin = 60
    width, height = size[0] - 2 * margin, size[1] - 2 * margin
    try:
        accent = colors.HexColor(plan.get("accent", "#1F2937"))
    except ValueError:
        stop(f"accent must look like #1F4E79, not {plan.get('accent')!r}")

    def style(name, **kw):
        kw.setdefault("fontName", regular)
        return ParagraphStyle(name, splitLongWords=1, **kw)

    body = style("body", fontSize=10.5, leading=15, spaceAfter=7)
    heads = {n: style(f"h{n}", fontName=bold, fontSize=s, leading=s * 1.25, spaceBefore=b,
                      spaceAfter=a, keepWithNext=1, textColor=accent)
             for n, s, b, a in ((1, 19, 6, 8), (2, 14, 12, 5), (3, 11.5, 9, 3))}
    caption = style("caption", fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"),
                    spaceAfter=8)
    sides = {"left": TA_LEFT, "right": TA_RIGHT, "center": TA_CENTER}

    def table(el):
        rows = el.get("rows") or []
        if not rows:
            stop("a table has no rows")
        count = max(len(r) for r in rows)
        shares = el.get("widths") or [1] * count
        if len(shares) != count:
            stop(f"table widths has {len(shares)} numbers for {count} columns")
        align = list(el.get("align") or [])
        align += ["left"] * (count - len(align))
        has_head = el.get("header", True)
        data = []
        for i, row in enumerate(rows):
            head = has_head and i == 0
            cells = []
            for j in range(count):
                cell = row[j] if j < len(row) else ""
                cells.append(Paragraph(marked(cell), style(
                    f"c{i}_{j}", fontName=bold if head else regular, fontSize=9, leading=12,
                    alignment=sides.get(align[j], TA_LEFT),
                    textColor=colors.white if head else colors.black)))
            data.append(cells)
        look = [("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9CED6")),
                ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
        if has_head:
            look.append(("BACKGROUND", (0, 0), (-1, 0), accent))
        made = Table(data, colWidths=[width * s / sum(shares) for s in shares],
                     repeatRows=1 if has_head else 0)
        made.setStyle(TableStyle(look))
        return [made, Spacer(1, 12)]

    def picture(el):
        img = Image(local_picture(el.get("path", ""), base))
        ratio = img.imageHeight / img.imageWidth
        w = float(el.get("width") or min(width, img.imageWidth))
        w = min(w, width)
        h = float(el["height"]) if el.get("height") else w * ratio
        if h > height - 40:
            w, h = w * (height - 40) / h, height - 40
        img.drawWidth, img.drawHeight, img.hAlign = w, h, "LEFT"
        parts = [img, Spacer(1, 4)]
        if el.get("caption"):
            parts.append(Paragraph(safe(el["caption"]), caption))
        return [KeepTogether(parts)]

    story = []
    for number, el in enumerate(plan.get("elements") or [], start=1):
        kind = el.get("type")
        if kind not in KINDS:
            stop(f"element {number}: unknown type {kind!r}. Known: {', '.join(KINDS)}")
        if kind == "heading":
            story.append(Paragraph(marked(el), heads[min(max(int(el.get("level", 1)), 1), 3)]))
        elif kind == "paragraph":
            story.append(Paragraph(marked(el), body))
        elif kind in ("bullets", "numbered"):
            items = [ListItem(Paragraph(marked(i), body), leftIndent=18) for i in el.get("items", [])]
            extra = {"bulletType": "1", "bulletFormat": "%s."} if kind == "numbered" else {"bulletType": "bullet",
                                                                     "start": "•"}
            story += [ListFlowable(items, leftIndent=18, bulletFontName=regular,
                                   bulletFontSize=10, **extra), Spacer(1, 5)]
        elif kind == "table":
            story += table(el)
        elif kind == "image":
            story += picture(el)
        elif kind == "spacer":
            story.append(Spacer(1, float(el.get("height", 12))))
        else:
            story.append(PageBreak())
    if not story:
        stop("the plan has no elements")

    class Numbered(Canvas):
        """Holds the pages back so each one can say 'Page 1 of 3'."""

        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.held = []

        def showPage(self):
            self.held.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self.held)
            for i, state in enumerate(self.held, start=1):
                self.__dict__.update(state)
                self.setFillColor(colors.HexColor("#555555"))
                self.setFont(regular, 8.5)
                if plan.get("page_numbers", True):
                    self.drawCentredString(size[0] / 2, 32, f"Page {i} of {total}")
                if plan.get("header"):
                    self.drawString(margin, size[1] - 36, str(plan["header"]))
                super().showPage()
            super().save()

    part = out_path + ".part"
    doc = SimpleDocTemplate(part, pagesize=size, title=str(plan.get("title", "")),
                            author=str(plan.get("author", "")), leftMargin=margin,
                            rightMargin=margin, topMargin=margin, bottomMargin=margin)
    try:
        doc.build(story, canvasmaker=Numbered)
        os.replace(part, out_path)
    finally:
        if os.path.exists(part):
            os.unlink(part)
    print(json.dumps({"output": out_path, "elements": len(plan["elements"]), "pages": doc.page}))
    return 0


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", help="Path to the JSON plan")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    add_overwrite_flag(parser)
    args = parser.parse_args()
    guard_output(args.output, args.overwrite, [args.plan])
    plan = load_json(args.plan)
    return build(plan, args.output, os.path.dirname(os.path.abspath(args.plan)))


if __name__ == "__main__":
    sys.exit(main())
