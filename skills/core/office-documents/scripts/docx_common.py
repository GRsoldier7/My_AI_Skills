#!/usr/bin/env python3
# MIT License. Shared helpers for the Word scripts. Rewritten for this team, see CREDITS.md.
"""Walk and change all text a reader can see.

python-docx skips text in content controls, tracked insertions, text boxes,
footnotes and endnotes. A rename that skips them leaves the old client name
in a proposal and still says "ok". These helpers work on the XML, so nothing
visible is skipped. Deleted text (w:del, w:moveFrom) is left alone.
"""
from __future__ import annotations

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
_PARSER = etree.XMLParser(resolve_entities=False, no_network=True)


def q(tag: str) -> str:
    return f"{{{W}}}{tag}"


_CHAR = {q("tab"): "\t", q("br"): "\n", q("cr"): "\n", q("noBreakHyphen"): "-"}
_GONE = {q("del"), q("moveFrom")}


def iter_part_roots(doc, notes: bool = True, headers: bool = True):
    """Yield the XML root of the body, each header and footer, and the notes."""
    yield doc.element.body
    for part in doc.part.package.iter_parts():
        name = str(part.partname)
        if not name.startswith("/word/"):
            continue
        short = name[6:]
        if headers and short.startswith(("header", "footer")) and hasattr(part, "element"):
            yield part.element
        elif notes and short in ("footnotes.xml", "endnotes.xml"):
            if hasattr(part, "element"):
                yield part.element
                continue
            cache = doc.part.__dict__.setdefault("_note_roots", {})
            if name not in cache:
                cache[name] = (part, etree.fromstring(part.blob, _PARSER))
            yield cache[name][1]


def save(doc, target) -> None:
    """Save, including changes in footnotes and endnotes."""
    for part, root in doc.part.__dict__.get("_note_roots", {}).values():
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8",
                                    standalone=True)
    doc.save(target)


def in_fallback(el) -> bool:
    """True for the second copy of a text box that old Word versions read."""
    return next(el.iterancestors(_FALLBACK), None) is not None


def iter_p(doc, notes: bool = True, headers: bool = True, fallback: bool = False):
    """Every w:p element: body, tables, content controls, text boxes, headers, notes."""
    for root in iter_part_roots(doc, notes, headers):
        for p in root.iter(q("p")):
            if fallback or not in_fallback(p):
                yield p


def iter_all_paragraphs(doc, include_headers_footers: bool = True):
    """Same walk as python-docx Paragraph objects (without notes)."""
    from docx.text.paragraph import Paragraph
    for p in iter_p(doc, notes=False, headers=include_headers_footers):
        yield Paragraph(p, doc._body)


def own_runs(p) -> list:
    """Visible runs of this paragraph, not those of a text box inside it."""
    out = []
    for r in p.iter(q("r")):
        for a in r.iterancestors():
            if a.tag in _GONE:
                break
            if a.tag == q("p"):
                if a is p:
                    out.append(r)
                break
    return out


def _units(p) -> list:
    """[(element, text)] for every visible character holder in the paragraph."""
    out = []
    for r in own_runs(p):
        for el in r:
            if el.tag == q("t"):
                out.append((el, el.text or ""))
            elif el.tag in _CHAR:
                out.append((el, _CHAR[el.tag]))
    return out


def p_text(p) -> str:
    return "".join(text for _, text in _units(p))


def _set_text(t, text: str) -> None:
    """Put text in a w:t; a line break or tab in it becomes a real one."""
    at, parent = t, t.getparent()
    for i, line in enumerate(text.split("\n")):
        for j, piece in enumerate(line.split("\t")):
            if i == j == 0:
                t.text = piece
                t.set(_SPACE, "preserve")
                continue
            mark = parent.makeelement(q("tab" if j else "br"), {})
            new = parent.makeelement(q("t"), {_SPACE: "preserve"})
            new.text = piece
            at.addnext(mark)
            mark.addnext(new)
            at = new


def replace_in_p(p, old: str, new: str) -> int:
    """Replace in one paragraph and keep the formatting of every other word.

    Matches are found once in the original text and replaced from the last to
    the first, so a new text that contains the old one ("Acme" -> "Acme LLC")
    is never matched again. The new text takes the formatting of the place
    where the match starts.
    """
    if not old:
        return 0
    full = p_text(p)
    starts, at = [], full.find(old)
    while at >= 0:
        starts.append(at)
        at = full.find(old, at + len(old))
    for start in reversed(starts):
        end, pos, first = start + len(old), 0, True
        for el, text in _units(p):
            u_start, u_end = pos, pos + len(text)
            pos = u_end
            if u_end <= start or u_start >= end:
                continue
            if el.tag != q("t"):
                if first:      # the match starts at a tab or line break
                    t = el.makeelement(q("t"), {})
                    el.addprevious(t)
                    _set_text(t, new)
                    first = False
                el.getparent().remove(el)
                continue
            cs, ce = max(start, u_start) - u_start, min(end, u_end) - u_start
            _set_text(el, text[:cs] + (new if first else "") + text[ce:])
            first = False
    return len(starts)


def replace_all(doc, old: str, new: str, headers: bool = True, notes: bool = True) -> int:
    """Replace everywhere. The old-Word copy of a text box is changed, not counted."""
    count = 0
    for p in list(iter_p(doc, notes, headers, fallback=True)):
        n = replace_in_p(p, old, new)
        count += 0 if in_fallback(p) else n
    return count
