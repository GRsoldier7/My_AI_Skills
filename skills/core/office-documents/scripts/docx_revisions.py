#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""List and resolve tracked changes in a .docx.

Subcommands:
  list        JSON list of revisions: id, author, date, type, text
  accept-all  accept every change
  reject-all  reject every change
  accept      accept one change by --id
  reject      reject one change by --id

Examples:
  docx_revisions.py list report.docx
  docx_revisions.py accept-all report.docx -o accepted.docx
  docx_revisions.py reject report.docx --id 3 -o out.docx

Covers inserted, deleted and moved text, inserted or deleted paragraph marks
and table rows, and format changes, in the body, tables, content controls,
text boxes, headers, footers and notes. What it cannot resolve (inserted or
deleted single table cells, a paragraph mark in front of a table) stays in the
file as a tracked change: it is listed under "not_resolved" and the exit code
is 3. Finish those in Word.
"""
from __future__ import annotations

import argparse
import json
import sys

from docx import Document

from _safe import add_overwrite_flag, guard_output, stop

from docx_common import in_fallback, iter_part_roots, q, save

NEW, OLD = {q("ins"), q("moveTo")}, {q("del"), q("moveFrom")}
KIND = {q("ins"): "insertion", q("del"): "deletion",
        q("moveTo"): "moved here", q("moveFrom"): "moved away"}
RANGES = [q(n) for n in ("moveFromRangeStart", "moveFromRangeEnd",
                         "moveToRangeStart", "moveToRangeEnd")]
CELLS = {q("cellIns"), q("cellDel"), q("cellMerge")}
RESTORE = {q("delText"): q("t"), q("delInstrText"): q("instrText")}
# The saved old properties leave these out, so a reject must keep them.
KEEP = {q("pPr"): {q("rPr"), q("sectPr")},
        q("sectPr"): {q("headerReference"), q("footerReference")},
        q("trPr"): {q("ins"), q("del")}}


def _is_format(el) -> bool:
    return isinstance(el.tag, str) and el.tag.endswith("PrChange") or el.tag == q("tblGridChange")


def _revisions(doc, rev_id=None) -> list:
    return [el for root in iter_part_roots(doc) for el in root.iter()
            if (el.tag in KIND or el.tag in CELLS or _is_format(el))
            and (rev_id is None or el.get(q("id")) == rev_id)]


def _kind(el) -> str:
    if el.tag in CELLS:
        return "table cell change"
    if el.tag not in KIND:
        return "format change"
    place = {q("rPr"): " (paragraph mark)", q("trPr"): " (table row)"}
    return KIND[el.tag] + place.get(el.getparent().tag, "")


def _record(el) -> dict:
    tags = (q("delText"), q("t")) if el.tag in OLD else (q("t"),)
    row = el.getparent().getparent() if el.getparent().tag == q("trPr") else el
    text = "" if _is_format(el) else "".join(t.text or "" for t in row.iter(*tags))
    return {"id": el.get(q("id")), "author": el.get(q("author")),
            "date": el.get(q("date")), "type": _kind(el), "text": text}


def _unwrap(el) -> None:
    for child in list(el):
        el.addprevious(child)
    el.getparent().remove(el)


def _undo_format(el) -> None:
    props, old = el.getparent(), next(iter(el), None)
    keep = [c for c in props if c.tag in KEEP.get(props.tag, ())]
    for child in list(props):
        props.remove(child)
    before = list(old) if old is not None else []
    for child in keep + before if props.tag == q("sectPr") else before + keep:
        props.append(child)


def _join_next(p) -> bool:
    """Remove this paragraph's mark: its text moves into the next paragraph."""
    nxt, props = p.getnext(), p.find(q("pPr"))
    if nxt is None or nxt.tag != q("p") or \
            props is not None and props.find(q("sectPr")) is not None:
        return False
    at = 1 if nxt.find(q("pPr")) is not None else 0
    for child in [c for c in p if c.tag != q("pPr")]:
        nxt.insert(at, child)
        at += 1
    p.getparent().remove(p)
    return True


def _apply(el, accept: bool) -> None:
    parent = el.getparent()
    if parent is None:
        return
    if _is_format(el):
        parent.remove(el) if accept else _undo_format(el)
        return
    if el.tag in CELLS:
        return
    stays = accept == (el.tag in NEW)
    if parent.tag == q("trPr"):
        row = parent.getparent()
        if stays:
            parent.remove(el)
            return
        table = row.getparent()
        table.remove(row)
        if table.tag == q("tbl") and table.find(q("tr")) is None \
                and table.getparent() is not None:
            table.getparent().remove(table)      # Word refuses a table without rows
    elif parent.tag == q("rPr"):
        p = parent.getparent().getparent()
        if stays:
            parent.remove(el)
        elif p is not None and p.tag == q("p") and p.getparent() is not None:
            _join_next(p)
    elif stays:
        for t in list(el.iter(*RESTORE)):
            t.tag = RESTORE[t.tag]
        _unwrap(el)
    else:
        parent.remove(el)


def resolve(doc, accept: bool, rev_id: str | None = None) -> tuple:
    """Returns (number resolved, {kind: number still in the file})."""
    targets = _revisions(doc, rev_id)
    if rev_id is not None and any(el.tag in (q("moveFrom"), q("moveTo")) for el in targets):
        stop("this change is one half of a move; use accept-all or reject-all, "
             "or resolve it in Word. Nothing written")
    count = sum(not in_fallback(el) for el in targets)
    # text first, paragraph marks last, so joined paragraphs hold the final text
    for el in sorted(targets, key=lambda e: e.getparent().tag == q("rPr") and e.tag in KIND):
        _apply(el, accept)
    if rev_id is None:
        for root in iter_part_roots(doc):
            for mark in list(root.iter(*RANGES)):
                mark.getparent().remove(mark)
    left = {}
    for el in _revisions(doc, rev_id):
        if not in_fallback(el):
            left[_kind(el)] = left.get(_kind(el), 0) + 1
    return count - sum(left.values()), left


def main() -> int:
    ap = argparse.ArgumentParser(
        description="List, accept, or reject tracked changes in a .docx.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, out=True):
        p.add_argument("path", help="input .docx")
        if out:
            p.add_argument("-o", "--output", required=True, help="output path")
            add_overwrite_flag(p)

    common(sub.add_parser("list", help="list revisions as JSON"), out=False)
    common(sub.add_parser("accept-all", help="accept every revision"))
    common(sub.add_parser("reject-all", help="reject every revision"))
    for name in ("accept", "reject"):
        p = sub.add_parser(name, help=f"{name} one revision by id")
        common(p)
        p.add_argument("--id", required=True, help="revision id (w:id)")

    args = ap.parse_args()
    if args.cmd != "list":
        guard_output(args.path, args.output, args.overwrite)
    doc = Document(args.path)

    if args.cmd == "list":
        revs = [_record(el) for el in _revisions(doc) if not in_fallback(el)]
        print(json.dumps({"ok": True, "revisions": revs}, ensure_ascii=False))
        return 0

    accept = args.cmd in ("accept-all", "accept")
    rev_id = getattr(args, "id", None)
    n, left = resolve(doc, accept, rev_id)
    if rev_id is not None and not n and not left:
        print(json.dumps({"ok": False,
                          "error": f"no revision with id {rev_id}"}))
        return 1
    out = args.output
    save(doc, out)
    print(json.dumps({"ok": not left, "output": out, "resolved": n,
                      "action": "accept" if accept else "reject",
                      **({"not_resolved": left} if left else {})},
                     ensure_ascii=False))
    return 3 if left else 0


if __name__ == "__main__":
    sys.exit(main())
