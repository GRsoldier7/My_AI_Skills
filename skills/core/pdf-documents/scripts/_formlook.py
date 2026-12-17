# MIT License. Added for this team; not part of the upstream skill.
"""Draw a text value inside a form field when the library's own drawing would lose
something: lines that need wrapping, text wider than the box, other alphabets."""
from __future__ import annotations

import io

from _pdfsafe import _plain, fonts_for, stop

MULTILINE, SECRET, COMB, COMBO = 1 << 12, 1 << 13, 1 << 24, 1 << 17
SMALLEST = 6.0


def inherited(node, key):
    """A value set on the field or on one of its parents."""
    while node is not None:
        if key in node:
            return node[key]
        parent = node.get("/Parent")
        node = parent.get_object() if parent is not None else None
    return None


def _font_size_and_color(widget, form):
    parts = str(inherited(widget, "/DA") or (form or {}).get("/DA") or "").split()
    size, color = 0.0, [0.0]
    for i, word in enumerate(parts):
        try:
            if word == "Tf":
                size = float(parts[i - 1])
            elif word in ("g", "rg", "k"):
                color = [float(v) for v in parts[i - {"g": 1, "rg": 3, "k": 4}[word]:i]]
        except ValueError:
            pass
    return size, color


def _set_color(canvas, values, stroke=False):
    values = [float(v) for v in values]
    kind = {1: "Gray", 3: "RGB", 4: "CMYKColor"}.get(len(values))
    if kind:
        getattr(canvas, f"set{'Stroke' if stroke else 'Fill'}{kind if kind != 'RGB' else 'ColorRGB'}")(*values)
    return bool(kind)


def _lines(text, font, size, width, wrap):
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase.pdfmetrics import stringWidth
    if not wrap:
        return [" ".join(text.split("\n"))]
    out = []
    for part in text.split("\n"):
        for line in simpleSplit(part, font, size, width) or [""]:
            while stringWidth(line, font, size) > width and len(line) > 1:   # one long word
                cut = len(line)
                while cut > 1 and stringWidth(line[:cut], font, size) > width:
                    cut -= 1
                out.append(line[:cut])
                line = line[cut:]
            out.append(line)
    return out


def _arrange(text, font, start, width, height, wrap):
    """(lines, size, fits): the largest size from start down that fits the box."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    size = start
    while True:
        lines = _lines(text, font, size, width, wrap)
        wide = max(stringWidth(line, font, size) for line in lines)
        tall = size * (1.2 * (len(lines) - 1) + 1.15)
        if wide <= width and (not wrap or tall <= height):
            return lines, size, True
        if size <= SMALLEST:
            return lines, size, False
        size = max(SMALLEST, size - 0.5)


def draw_value(writer, widget, text, form, always=False):
    """Give the field its own look when needed, or always. Returns None (the library's look is
    fine), "ok", "smaller" (a smaller letter size was needed) or "cut" (too long)."""
    from pypdf import PdfReader
    from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject,
                               FloatObject, NameObject)
    from reportlab.pdfgen import canvas
    text = str(text).replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    flags = int(inherited(widget, "/Ff") or 0)
    kind, plain = str(inherited(widget, "/FT")), _plain(text)
    look = widget.get("/MK") or {}
    turn = int(look.get("/R", 0) or 0) % 360
    if kind == "/Tx" and flags & SECRET:
        text, plain, always = "*" * len(text), True, True
    if kind == "/Ch" and not flags & COMBO:
        if not plain or turn or always:
            stop("this list box cannot be drawn here (letters outside Western European, a "
                 "turned box, or codes with their own labels). Nothing was written.", 3)
        return None
    if kind == "/Tx" and flags & COMB and inherited(widget, "/MaxLen"):
        if turn:
            stop("a turned field with one box per letter cannot be drawn here. "
                 "Nothing was written.", 3)
        if not plain:
            stop("a field with one box per letter cannot show letters outside Western "
                 "European here. Nothing was written.", 3)
        return None
    many = kind == "/Tx" and bool(flags & MULTILINE)
    x0, y0, x1, y1 = (float(v) for v in widget["/Rect"])
    width, height = abs(x1 - x0), abs(y1 - y0)
    if turn in (90, 270):
        width, height = height, width
    font = fonts_for(text)[0]
    asked, color = _font_size_and_color(widget, form)
    start = asked or (12.0 if many else min(12.0, max(SMALLEST, height * 0.7)))
    lines, size, fits = _arrange(text, font, start, width - 4, height - 2, many)
    if plain and not many and fits and size == start and not turn and not always:
        return None
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    edge = look.get("/BC")
    thick = float((widget.get("/BS") or {}).get("/W", 1)) if edge else 0
    if look.get("/BG") and _set_color(c, look["/BG"]):
        c.rect(0, 0, width, height, stroke=0, fill=1)
    if thick and _set_color(c, edge, stroke=True):
        c.setLineWidth(thick)
        c.rect(thick / 2, thick / 2, width - thick, height - thick, stroke=1, fill=0)
    _set_color(c, color)
    c.setFont(font, size)
    y = height - 1 - size * 0.95 if many else (height - size) / 2 + size * 0.22
    side = int(inherited(widget, "/Q") or 0)
    for line in lines:
        if side == 1:
            c.drawCentredString(width / 2, y, line)
        elif side == 2:
            c.drawRightString(width - 2, y, line)
        else:
            c.drawString(2, y, line)
        y -= size * 1.2
    c.save()
    page = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
    stream = DecodedStreamObject()
    stream.set_data(page.get_contents().get_data())
    stream[NameObject("/Type")] = NameObject("/XObject")
    stream[NameObject("/Subtype")] = NameObject("/Form")
    stream[NameObject("/BBox")] = ArrayObject(FloatObject(v) for v in (0, 0, width, height))
    matrix = {90: (0, 1, -1, 0, height, 0), 180: (-1, 0, 0, -1, width, height),
              270: (0, -1, 1, 0, 0, width)}.get(turn)
    if matrix:
        stream[NameObject("/Matrix")] = ArrayObject(FloatObject(v) for v in matrix)
    stream[NameObject("/Resources")] = page["/Resources"].clone(writer)
    widget[NameObject("/AP")] = DictionaryObject(
        {NameObject("/N"): writer._add_object(stream)})
    return "cut" if not fits else "smaller" if asked and size < asked else "ok"
