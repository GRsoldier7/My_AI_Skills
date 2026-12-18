#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Fill AcroForm fields from a UTF-8 JSON file; optionally flatten.

The JSON is a flat object: {"FieldName": "value", "Agree": true, ...}
- text fields: strings
- checkboxes: true/false (or an explicit on-state name like "/Yes")
- radio / dropdown: the export value as a string (see pdf_read.py --fields "options")

Every answer is drawn here, so a viewer shows what you see in pdf_page_image.py.
Flattening draws every field's own look into the page, then removes the fields.
Look at the result with pdf_page_image.py before you send it.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys

from _pdfsafe import (add_overwrite_flag, add_password_flag, add_signature_flag,
                      guard_output, guard_signed, load_json, open_pdf, read_password, stop,
                      utf8_stdio, whole_copy, write_pdf)
from _formlook import COMBO, draw_value, inherited


def check_choice(field, value) -> str | None:
    """Why value cannot be picked in this button or list field, or None."""
    kind, flags = str(field.get("/FT")), int(field.get("/Ff", 0) or 0)
    if kind == "/Btn":
        states = [str(s) for s in (field.get("/_States_") or [])]
        if states and str(value) not in states + ["/Off"]:
            return f"{value!r} is not one of {states}"
    if kind == "/Ch" and not flags & (1 << 18):  # bit 19: typing your own text is allowed
        allowed = set()
        for item in field.get("/_States_") or field.get("/Opt") or []:
            allowed.update(str(x) for x in (item if isinstance(item, list) else [item]))
        if allowed and str(value) not in allowed:
            return f"{value!r} is not one of {sorted(allowed)}"
    return None


def full_name(widget) -> str:
    """The name pypdf's get_fields() uses: every /T from the top, joined by dots."""
    names, node = [], widget
    while node is not None:
        if node.get("/T") is not None:
            names.append(str(node["/T"]))
        parent = node.get("/Parent")
        node = parent.get_object() if parent is not None else None
    return ".".join(reversed(names))


def widgets(page):
    for ref in page.get("/Annots") or []:
        w = ref.get_object()
        if w.get("/Subtype") == "/Widget":
            yield w


def shown_text(widget, value) -> str:
    """A list choice can store a short code and show a longer text."""
    for item in inherited(widget, "/Opt") or []:
        item = item.get_object()
        if isinstance(item, list) and len(item) > 1 and str(item[0]) == str(value):
            return str(item[1])
    return str(value)


def stored_code(options, value) -> str:
    """The code that belongs to a label, when someone gave the label."""
    pairs = [[str(x) for x in o.get_object()] for o in options
             if isinstance(o.get_object(), list) and len(o.get_object()) > 1]
    if any(value == pair[0] for pair in pairs):
        return value
    return next((pair[0] for pair in pairs if pair[1] == value), value)


def without_look(writer) -> set[str]:
    """Names of fields that have a box on a page and no drawn appearance yet."""
    return {full_name(w) for page in writer.pages for w in widgets(page)
            if not (w.get("/AP") or {}).get("/N")}


def burn_fields(writer) -> None:
    """Draw each visible field's normal appearance into its page (PDF 32000-1, 12.5.5)."""
    from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject,
                               NameObject, StreamObject)
    for page in writer.pages:
        draw = []
        for w in widgets(page):
            if int(w.get("/F", 0) or 0) & (2 | 32):  # hidden, or not shown on screen
                continue
            look = (w.get("/AP") or {}).get("/N")
            ref, look = look, look.get_object() if look is not None else None
            if look is not None and not isinstance(look, StreamObject):  # one look per state
                state = w.get("/AS", "/Off")
                ref = look.raw_get(state) if state in look else None
                look = ref.get_object() if ref is not None else None
            if look is None or "/BBox" not in look:
                continue
            x0, y0, x1, y1 = (float(v) for v in look["/BBox"])
            a, b, c, d, e, f = (float(v) for v in look.get("/Matrix", (1, 0, 0, 1, 0, 0)))
            corners = [(a * x + c * y + e, b * x + d * y + f)
                       for x in (x0, x1) for y in (y0, y1)]
            left, low = min(p[0] for p in corners), min(p[1] for p in corners)
            wide = max(p[0] for p in corners) - left
            high = max(p[1] for p in corners) - low
            r = [float(v) for v in w["/Rect"]]
            rx, ry = min(r[0], r[2]), min(r[1], r[3])
            if not wide or not high:
                continue
            sx, sy = abs(r[2] - r[0]) / wide, abs(r[3] - r[1]) / high
            look[NameObject("/Type")] = NameObject("/XObject")
            look[NameObject("/Subtype")] = NameObject("/Form")
            draw.append((look.indirect_reference or writer._add_object(look),
                         (sx, 0, 0, sy, rx - left * sx, ry - low * sy)))
        if not draw:
            continue
        # A page can share its resources with other pages: copy before adding to them.
        res = DictionaryObject(page.get("/Resources", DictionaryObject()).get_object())
        xobj = DictionaryObject(res.get("/XObject", DictionaryObject()).get_object())
        ops = []
        for i, (ref, m) in enumerate(draw):
            name = f"/BurntField{i}"
            while name in xobj:
                name += "x"
            xobj[NameObject(name)] = ref
            ops.append("q " + " ".join(f"{v:.5f}" for v in m) + f" cm {name} Do Q")
        res[NameObject("/XObject")] = xobj
        page[NameObject("/Resources")] = res

        def stream(text):
            s = DecodedStreamObject()
            s.set_data(text.encode("ascii"))
            return writer._add_object(s)
        old = page.raw_get("/Contents") if "/Contents" in page else ArrayObject()
        old = old if isinstance(old.get_object(), ArrayObject) is False else old.get_object()
        page[NameObject("/Contents")] = ArrayObject(
            [stream("q\n"), *(old if isinstance(old, ArrayObject) else [old]),
             stream("\nQ\n" + "\n".join(ops) + "\n")])


def main() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="Fill PDF AcroForm fields from JSON (pypdf).")
    parser.add_argument("pdf", help="Input form PDF")
    parser.add_argument("--fields-json", required=True, help="UTF-8 JSON file of field values")
    parser.add_argument("-o", "--output", required=True, help="Output PDF path")
    parser.add_argument("--skip-missing", action="store_true",
                        help="Go on when a name in the JSON is not a field in the form")
    parser.add_argument("--drop-xfa", action="store_true",
                        help="Remove the XFA layer and fill the plain fields under it")
    parser.add_argument("--flatten", action="store_true",
                        help="Draw the values into the page and remove the fields")
    add_password_flag(parser)
    add_overwrite_flag(parser)
    add_signature_flag(parser)
    args = parser.parse_args()

    from pypdf.generic import BooleanObject, NameObject, NumberObject

    values = load_json(args.fields_json)
    if not isinstance(values, dict):
        stop("the JSON must be an object: {\"field name\": \"value\"}")
    empty = [k for k, v in values.items() if v is None or isinstance(v, dict)]
    if empty:
        stop(f"no usable value for: {empty}. Nothing was written.")

    guard_output(args.output, args.overwrite, [args.pdf, args.fields_json])
    reader = open_pdf(args.pdf, read_password(args.password_file), need="fill")
    guard_signed(reader, args.pdf, args.accept_signature_loss)
    form = reader.trailer["/Root"].get("/AcroForm")
    if form is not None and "/XFA" in form.get_object() and not args.drop_xfa:
        stop("this is an Adobe XFA form. Most viewers would show the old values after "
             "filling. Ask for a plain PDF version, or fill it in Adobe Acrobat.", 6)
    available = set((reader.get_fields() or {}).keys())
    missing = [name for name in values if name not in available]
    if not available:
        stop("this PDF has no fillable fields. See references/forms.md, 'Forms without fields'.")
    if missing and not args.skip_missing:
        stop(f"these names are not fields in the form: {missing}. Nothing was written. "
             "List the real names with pdf_read.py --fields, or pass --skip-missing.")

    writer = whole_copy(reader)

    # Normalize checkbox booleans to the field's actual on-state name
    # (e.g. "/Yes"): pypdf does not reliably map bare True to the on-state.
    field_info = reader.get_fields() or {}
    limits = {full_name(w): int(inherited(w, "/MaxLen") or 0)
              for page in writer.pages for w in widgets(page)
              if str(inherited(w, "/FT")) == "/Tx"}
    codes = {full_name(w): inherited(w, "/Opt") for page in writer.pages for w in widgets(page)
             if str(inherited(w, "/FT")) == "/Ch"}
    fill = {}
    for name, value in values.items():
        if name not in available:
            continue
        if isinstance(value, bool):
            states = [str(s) for s in (field_info[name].get("/_States_") or [])]
            on_state = next((s for s in states if s != "/Off"), "/Yes")
            value = on_state if value else "/Off"
        if str(field_info[name].get("/FT")) == "/Btn":       # "Yes" means the state "/Yes"
            states = [str(s) for s in (field_info[name].get("/_States_") or [])]
            if str(value) not in states and f"/{value}" in states + ["/Off"]:
                value = f"/{value}"
        wrong = check_choice(field_info[name], value)
        if wrong:
            stop(f"{name}: {wrong}. Nothing was written.")
        if str(field_info[name].get("/FT")) == "/Ch" and isinstance(value, str):
            value = stored_code(codes.get(name) or [], value)
        limit = limits.get(name)
        if limit and len(str(value)) > limit:
            stop(f"{name}: the form allows {limit} characters, and this value has "
                 f"{len(str(value))}. Nothing was written.")
        fill[name] = value
    # Fields the JSON leaves out keep the look they have. When one has a value and no
    # look yet, it would not be shown, so write its current value again.
    to_write = dict(fill)
    bare = without_look(writer)
    for name, info in field_info.items():
        if name in bare and info.get("/V") not in (None, "") and str(info.get("/FT")) != "/Sig":
            to_write.setdefault(name, info["/V"])
    for page in writer.pages:                  # the library cannot draw these and would crash
        for w in widgets(page):
            if full_name(w) in to_write and str(inherited(w, "/FT")) == "/Ch" \
                    and not int(inherited(w, "/Ff") or 0) & COMBO \
                    and any(isinstance(o.get_object(), list) for o in inherited(w, "/Opt") or []):
                stop(f"{full_name(w)}: a list box whose choices have codes and labels cannot be "
                     "drawn here. Nothing was written.", 3)
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # its warning about letters: we redraw those
    for page in writer.pages:
        # On a turned page the library swaps the box's width and height, and the text is
        # squashed. A box lives in the unturned page, so hide the turn while it draws.
        own = page.get("/Rotate")
        page[NameObject("/Rotate")] = NumberObject(0)
        writer.update_page_form_field_values(page, to_write, auto_regenerate=False)
        if own is None:
            del page["/Rotate"]
        else:
            page[NameObject("/Rotate")] = own

    root = writer._root_object
    results = {}
    for page in writer.pages:
        for w in widgets(page):
            name = full_name(w)
            if name in to_write and str(inherited(w, "/FT")) in ("/Tx", "/Ch"):
                value = to_write[name]
                label = shown_text(w, value) if not isinstance(value, list) else None
                done = draw_value(writer, w, label, root["/AcroForm"],
                                  always=label != str(value)) if label else None
                results.setdefault(done, set()).add(name)
    narrow = sorted(results.get("cut", ()))
    if narrow and args.flatten:
        stop(f"the text is too long for the box, even in small letters: {narrow}. It would "
             "be cut off on the page. Shorten it. Nothing was written.", 3)
    if args.drop_xfa and "/AcroForm" in root:
        root["/AcroForm"].get_object().pop(NameObject("/XFA"), None)
    flattened = args.flatten
    if args.flatten:
        # Remove the fields afterwards and keep links and comments.
        burn_fields(writer)
        from pypdf.generic import ArrayObject
        for page in writer.pages:
            annots = page.get("/Annots")
            if not annots:
                continue
            kept = ArrayObject(
                ref for ref in annots
                if ref.get_object().get("/Subtype") != "/Widget")
            if kept:
                page[NameObject("/Annots")] = kept
            else:
                page.pop(NameObject("/Annots"), None)
        root.pop(NameObject("/AcroForm"), None)
    elif "/AcroForm" in root:
        # Every answer has its look now. A viewer that draws them again loses letters
        # its own font does not have.
        root["/AcroForm"][NameObject("/NeedAppearances")] = BooleanObject(False)

    write_pdf(writer, args.output, [reader])
    print(json.dumps({"output": args.output, "filled": sorted(fill), "skipped": missing,
                      "flattened": flattened, "maybe_too_long": narrow,
                      "smaller_letters": sorted(results.get("smaller", ()))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
