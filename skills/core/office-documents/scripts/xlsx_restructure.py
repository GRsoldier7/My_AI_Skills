#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Reference-aware row/column insert and delete for .xlsx workbooks.

Unlike plain openpyxl insert_rows/delete_cols (and xlsx_edit.py's thin
wrappers), this script also rewrites everything that points at the moved
cells:

  * formula references in ALL sheets, including absolute refs ($B$2),
    ranges (B2:B9), and cross-sheet refs ('My Sheet'!A1 / Data!$B$8).
    References into a deleted region become #REF!.
  * merged-cell ranges (shifted; expanded when they span the insertion
    point; removed when fully deleted)
  * autofilter range, freeze panes, data-validation ranges,
    conditional-formatting applied ranges (sqref)
  * native table (ListObject) refs on the edited sheet
  * workbook-scope defined names that point at the edited sheet
  * row heights / column widths

It prints a JSON report of every rewrite it made and lists what it
could NOT shift (chart anchors, images, conditional-format RULE
formulas). Full rules and limits: references/restructuring.md.

One structural operation per invocation:

Usage:
  xlsx_restructure.py book.xlsx --sheet Data --insert-rows 3:2
  xlsx_restructure.py book.xlsx --sheet Data --delete-rows 5
  xlsx_restructure.py book.xlsx --sheet Data --insert-cols B:1 --out new.xlsx
  xlsx_restructure.py book.xlsx --sheet Data --delete-cols 4:2
"""
from __future__ import annotations

import argparse
import json
from copy import copy
import re
import sys

from openpyxl.worksheet.formula import ArrayFormula
from openpyxl import load_workbook

from _safe import add_overwrite_flag, guard_output, lossy_parts, stop
from _xlrefs import by_hand, column_users, rewrite_all, table_users
from openpyxl.formatting.formatting import ConditionalFormattingList
from openpyxl.utils import (column_index_from_string, get_column_letter,
                            range_boundaries)
from openpyxl.worksheet.table import TableColumn

# A1-style reference, optionally sheet-qualified, optionally a range.
# Guards: not preceded by a word char/$/. (avoids ABC123 identifiers) and
# not followed by a word char or "(" (avoids function names like LOG10().
SHEET_PATTERN = r"(?:'(?:[^']|'')+'|[^\W\d][\w.]*)!"
# A reference may follow ":" only after ")", as in INDEX(...):B5.
BEFORE = r"(?:(?<![\w$.:!'])|(?<=\):))"
REF_RE = re.compile(
    BEFORE + rf"(?P<sheet>{SHEET_PATTERN})?"
    r"(?P<start>\$?[A-Za-z]{1,3}\$?[0-9]{1,7})"
    r"(?::(?P<end>\$?[A-Za-z]{1,3}\$?[0-9]{1,7}))?"
    r"(?![\w(!])")
WHOLE_COL_RE = re.compile(
    BEFORE + rf"(?P<sheet>{SHEET_PATTERN})?"
    r"(?P<start>\$?[A-Za-z]{1,3}):(?P<end>\$?[A-Za-z]{1,3})"
    r"(?![\w(!'])")
WHOLE_ROW_RE = re.compile(
    BEFORE + rf"(?P<sheet>{SHEET_PATTERN})?"
    r"(?P<start>\$?[0-9]{1,7}):(?P<end>\$?[0-9]{1,7})"
    r"(?![\w(!'])")
# String literals and innermost [...] groups (table column names in structured
# references such as Table1[[A:B]]) are copied through unrewritten. So are
# references to another workbook ('[1]Price List'!B2) and to a run of sheets
# (Jan:Mar!B2): Excel does not shift those either when one sheet changes.
SPOT = r"[$\w:.]+"
LITERAL_RE = re.compile(
    r'"(?:[^"]|"")*"'
    rf"|'(?:[^'\[]|'')*\[[^\]]*\](?:[^']|'')*'!{SPOT}"
    rf"|\[[^\[\]]*\][^\W\d][\w.]*(?::[\w.]+)?!{SPOT}"
    rf"|(?<![\w$.!'])(?P<first>[^\W\d][\w.]*):[^\W\d][\w.]*!{SPOT}"
    r"|\[[^\[\]]*\]")
# B2:Data!C3 and Data!B2:Data!C3 are legal and very rare; not followed here.
ODD_RANGE = re.compile(r"(?<![\w$.'])\$?[A-Za-z]{1,3}\$?\d+:(?:'(?:[^']|'')+'|[^\W\d][\w.]*)!")
COORD_RE = re.compile(r"^(\$?)([A-Za-z]{1,3})(\$?)([0-9]+)$")


def shift_point(v, idx, n, delete):
    """New 1-based index for a single row/col, or None if deleted."""
    if delete:
        if v < idx:
            return v
        if v >= idx + n:
            return v - n
        return None
    return v + n if v >= idx else v


def shift_span(a, b, idx, n, delete):
    """New (start, end) for an inclusive span, or None if fully deleted."""
    if delete:
        na = a if a < idx else (a - n if a >= idx + n else idx)
        nb = b if b < idx else (b - n if b >= idx + n else idx - 1)
        return None if na > nb else (na, nb)
    return (a + n if a >= idx else a, b + n if b >= idx else b)


def shift_range(rng, axis, idx, n, delete):
    """Shift an A1 range string (no sheet prefix). None = fully deleted."""
    min_col, min_row, max_col, max_row = range_boundaries(rng)
    if axis == "rows":
        span = shift_span(min_row, max_row, idx, n, delete)
        if span is None:
            return None
        min_row, max_row = span
    else:
        span = shift_span(min_col, max_col, idx, n, delete)
        if span is None:
            return None
        min_col, max_col = span
    start = f"{get_column_letter(min_col)}{min_row}"
    end = f"{get_column_letter(max_col)}{max_row}"
    return start if start == end and ":" not in rng else f"{start}:{end}"


class RefRewriter:
    """Rewrite A1 references in formula-like text for one shift op."""

    def __init__(self, target_sheet, axis, idx, n, delete, sheets=()):
        self.target = target_sheet.lower()
        self.sheets = {s.lower() for s in sheets}
        self.kept = set()       # references to a run of sheets, for the report
        self.axis, self.idx, self.n, self.delete = axis, idx, n, delete

    def _shift_coord(self, coord):
        m = COORD_RE.match(coord)
        col_abs, col, row_abs, row = m.groups()
        ci, ri = column_index_from_string(col.upper()), int(row)
        if self.axis == "rows":
            ri = shift_point(ri, self.idx, self.n, self.delete)
            if ri is None:
                return None
        else:
            ci = shift_point(ci, self.idx, self.n, self.delete)
            if ci is None:
                return None
        return f"{col_abs}{get_column_letter(ci)}{row_abs}{ri}"

    def _shift_pair(self, start, end):
        """Shift a range preserving $ flags; None = collapsed to #REF!."""
        new_start = self._shift_coord(start)
        new_end = self._shift_coord(end)
        if new_start is None or new_end is None:
            # spans may survive partial deletion: clamp via span math
            s, e = COORD_RE.match(start), COORD_RE.match(end)
            if self.axis == "rows":
                span = shift_span(int(s.group(4)), int(e.group(4)),
                                  self.idx, self.n, self.delete)
                if span is None:
                    return None
                new_start = f"{s.group(1)}{s.group(2)}{s.group(3)}{span[0]}"
                new_end = f"{e.group(1)}{e.group(2)}{e.group(3)}{span[1]}"
            else:
                span = shift_span(column_index_from_string(s.group(2).upper()),
                                  column_index_from_string(e.group(2).upper()),
                                  self.idx, self.n, self.delete)
                if span is None:
                    return None
                new_start = (f"{s.group(1)}{get_column_letter(span[0])}"
                             f"{s.group(3)}{s.group(4)}")
                new_end = (f"{e.group(1)}{get_column_letter(span[1])}"
                           f"{e.group(3)}{e.group(4)}")
        return new_start, new_end

    def _targets_sheet(self, prefix, home_sheet):
        if prefix:
            name = prefix[:-1]
            if name.startswith("'"):
                name = name[1:-1].replace("''", "'")
            ref_sheet = name
        else:
            ref_sheet = home_sheet
        return ref_sheet.lower() == self.target

    def _sub(self, match, home_sheet):
        prefix = match.group("sheet") or ""
        if not self._targets_sheet(prefix, home_sheet):
            return match.group(0)
        start, end = match.group("start"), match.group("end")
        if end is None:
            new = self._shift_coord(start)
            return prefix + ("#REF!" if new is None else new)
        pair = self._shift_pair(start, end)
        return (prefix + "#REF!" if pair is None
                else f"{prefix}{pair[0]}:{pair[1]}")

    def _sub_whole(self, match, home_sheet, axis):
        prefix = match.group("sheet") or ""
        if axis != self.axis or not self._targets_sheet(prefix, home_sheet):
            return match.group(0)
        start, end = match.group("start"), match.group("end")
        start_abs, end_abs = start.startswith("$"), end.startswith("$")
        if axis == "cols":
            a = column_index_from_string(start.lstrip("$").upper())
            b = column_index_from_string(end.lstrip("$").upper())
        else:
            a, b = int(start.lstrip("$")), int(end.lstrip("$"))
        span = shift_span(a, b, self.idx, self.n, self.delete)
        if span is None:
            return prefix + "#REF!"
        if axis == "cols":
            new_start, new_end = map(get_column_letter, span)
        else:
            new_start, new_end = map(str, span)
        return (f"{prefix}{'$' if start_abs else ''}{new_start}:"
                f"{'$' if end_abs else ''}{new_end}")

    def _rewrite_segment(self, text, home_sheet):
        text = WHOLE_COL_RE.sub(
            lambda m: self._sub_whole(m, home_sheet, "cols"), text)
        text = WHOLE_ROW_RE.sub(
            lambda m: self._sub_whole(m, home_sheet, "rows"), text)
        return REF_RE.sub(lambda m: self._sub(m, home_sheet), text)

    def rewrite(self, text, home_sheet):
        """Rewrite refs outside quoted string literals. Returns new text."""
        for odd in ODD_RANGE.finditer(re.sub(r'"(?:[^"]|"")*"', '""', text)):
            if odd.group(0).split(":")[0].lower() not in self.sheets:
                stop(f"the formula {text!r} has a range with a sheet name in its second half; "
                     f"this script cannot shift it. Nothing written", 3)
        out, pos = [], 0
        for lit in LITERAL_RE.finditer(text):
            if lit.group("first"):
                self.kept.add(lit.group(0))
            out.append(self._rewrite_segment(text[pos:lit.start()], home_sheet))
            out.append(lit.group(0))
            pos = lit.end()
        out.append(self._rewrite_segment(text[pos:], home_sheet))
        return "".join(out)


MAX_SPLIT = 512  # a style on all 16,384 columns is split only this far


def shift_dimensions(dims, idx, n, delete, is_row):
    """Rebuild a row/column dimensions map with shifted keys."""
    if not is_row:
        # One entry can cover several columns (min..max). Split it first, so
        # an insert or delete inside the group moves only the right columns.
        for key, dim in list(dims.items()):
            first, last = dim.min or 0, dim.max or 0
            for col in range(first + 1, min(last, MAX_SPLIT) + 1):
                letter = get_column_letter(col)
                if letter not in dims:
                    twin = copy(dim)
                    twin.index, twin.min, twin.max = letter, col, col
                    dims[letter] = twin
            if first and last > first:
                dim.min = dim.max = column_index_from_string(key)
    items = list(dims.items())
    saved = {}
    for key, dim in items:
        pos = key if is_row else column_index_from_string(key)
        new = shift_point(pos, idx, n, delete)
        if new is None:
            del dims[key]
        elif new != pos:
            saved[new if is_row else get_column_letter(new)] = dim
            del dims[key]
    for key, dim in saved.items():
        if is_row:
            dim.index = key
        else:
            dim.index = key
            dim.min = dim.max = column_index_from_string(key)
        dims[key] = dim
    return len(saved)


def _links(sheet):
    """{id: (cell, link)} for every linked cell of a sheet."""
    cells = (sheet._cells[key] for key in sorted(sheet._cells))
    return {id(c.hyperlink): (c, c.hyperlink) for c in cells
            if getattr(c, "hyperlink", None) is not None}


def _move_links(ws, before, report):
    """openpyxl moves a linked cell but leaves its link at the old address."""
    for cell, link in _links(ws).values():
        old = before.pop(id(link), cell.coordinate)
        link.ref = cell.coordinate
        if old != link.ref:
            report["hyperlinks"].append({"from": old, "to": link.ref})
    report["hyperlinks"] += [{"from": ref, "to": None} for ref in before.values()]


def _rewrite_formulas(wb, ws, rewriter, report):
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, ArrayFormula):
                cell.value.ref = shift_range(cell.value.ref, rewriter.axis, rewriter.idx,
                                             rewriter.n, rewriter.delete) or cell.coordinate
    for item in rewrite_all(wb, rewriter.rewrite):
        if item["cell"].startswith("name "):
            report["defined_names"][item["cell"][5:]] = {"from": item["from"], "to": item["to"]}
            continue
        if item["cell"].startswith(("dropdown", "conditional")) \
                and "#REF!" in item["to"] and "#REF!" not in item["from"]:
            stop(f"the {item['cell']} in sheet {item['sheet']!r} reads a cell that would be "
                 f"deleted ({item['from']}). Nothing written. Change that rule first", 3)
        report["formulas"].append(item)


def check_tables(wb, ws, axis, idx, n, delete):
    """Stop before a change that would leave a table Excel cannot open."""
    for table in ws.tables.values() if delete else ():
        left, top, right, bottom = range_boundaries(table.ref)
        low, high = (top, bottom) if axis == "rows" else (left, right)
        if shift_span(low, high, idx, n, True) is None:          # the whole table goes
            for sheet, place in table_users(wb, table.displayName):
                at = re.fullmatch(r"([A-Z]+)(\d+)", place)
                spot = at and (int(at[2]) if axis == "rows" else column_index_from_string(at[1]))
                if place.startswith(f"table {table.displayName},") \
                        or sheet == ws.title and spot and idx <= spot < idx + n:
                    continue
                stop(f"{sheet}!{place} uses table {table.displayName}, and this change would "
                     f"remove the table. Nothing written. Change that formula first", 3)
            continue
        gone = range(max(low, idx), min(high, idx + n - 1) + 1)
        name = table.displayName
        if axis == "cols":
            names = [table.tableColumns[i - left].name for i in gone]
            for sheet, place, hit in column_users(wb, ws, table, names):
                at = re.fullmatch(r"([A-Z]+)\d+", place)
                goes = sheet == ws.title and (
                    place in [f"table {name}, column {c}" for c in names]
                    or at and idx <= column_index_from_string(at[1]) < idx + n)
                if not goes:
                    stop(f"{sheet}!{place} uses column {hit!r} of table "
                         f"{name}. Nothing written. Change that formula first", 3)
            continue
        body = range(top + (1 if table.headerRowCount is None else table.headerRowCount),
                     bottom + 1 - (table.totalsRowCount or 0))
        if any(r not in body for r in gone):
            stop(f"row {next(r for r in gone if r not in body)} is the heading or total row of "
                 f"table {name}. Nothing written", 3)
        if len(gone) == len(body):
            stop(f"table {name} needs at least one row under its heading. Nothing written", 3)


def shift_filter(flt, axis, idx, n, delete):
    """Move a filter with its range; a filtered column keeps its own setting."""
    left = range_boundaries(flt.ref)[0]
    flt.ref = new = shift_range(flt.ref, axis, idx, n, delete)
    if flt.sortState is not None:
        flt.sortState = None             # only remembers the last sort
    if new is None or axis == "rows":
        return new
    keep = []
    for col in flt.filterColumn:
        at = shift_point(left + col.colId, idx, n, delete)
        if at is not None:
            col.colId = at - range_boundaries(new)[0]
            keep.append(col)
    flt.filterColumn = keep
    return new


def resize_table(ws, table, old, axis, idx, n, delete):
    """One column entry per sheet column, each with the text of its heading cell."""
    if axis == "rows":
        return
    left, top, right, _ = range_boundaries(old)
    cols = list(table.tableColumns)
    if delete:
        cols = [c for i, c in enumerate(cols) if not idx <= left + i < idx + n]
    elif left < idx <= right:
        used, fresh, k = {c.name.lower() for c in cols}, [], 0
        new_id = max(c.id for c in cols)
        while len(fresh) < n:
            k += 1
            if f"column{k}" not in used:
                new_id += 1
                fresh.append(TableColumn(id=new_id, name=f"Column{k}"))
        cols[idx - left:idx - left] = fresh
        if table.headerRowCount != 0:
            for i, col in enumerate(fresh):
                cell = ws.cell(row=top, column=idx + i, value=col.name)
                cell._style = copy(ws.cell(row=top, column=idx - 1)._style)
    table.tableColumns = cols


def _shift_freeze_panes(ws, axis, idx, n, delete, report):
    m = COORD_RE.match(ws.freeze_panes)
    ci = column_index_from_string(m.group(2).upper())
    ri = int(m.group(4))
    if axis == "rows":
        ri = shift_point(ri, idx, n, delete) or max(idx, 2)
    else:
        ci = shift_point(ci, idx, n, delete) or max(idx, 2)
    new = f"{get_column_letter(ci)}{ri}"
    if new != ws.freeze_panes:
        report["freeze_panes"] = {"from": ws.freeze_panes, "to": new}
        ws.freeze_panes = new


def _shift_print(ws, axis, idx, n, delete, report):
    if ws.print_area:
        old = ws.print_area
        parts = [p.rsplit("!", 1)[-1].replace("$", "")
                 for p in re.split(r",(?=(?:[^']*'[^']*')*[^']*$)", old)]
        parts = [shift_range(p, axis, idx, n, delete) for p in parts]
        ws.print_area = ",".join(p for p in parts if p) or None
        if ws.print_area != old:
            report["print_area"] = {"from": old, "to": ws.print_area}
    field = "print_title_rows" if axis == "rows" else "print_title_cols"
    titles = getattr(ws, field)
    if titles:
        first, last = titles.replace("$", "").split(":")
        num = int if axis == "rows" else column_index_from_string
        span = shift_span(num(first), num(last), idx, n, delete)
        back = str if axis == "rows" else get_column_letter
        new = None if span is None else f"{back(span[0])}:{back(span[1])}"
        setattr(ws, field, new)
        if new != f"{first}:{last}":
            report[field] = {"from": titles, "to": new}
    breaks = ws.row_breaks if axis == "rows" else ws.col_breaks
    for brk in list(breaks.brk):
        at = shift_point(brk.id, idx, n, delete)
        if at is None:
            breaks.brk.remove(brk)
        else:
            brk.id = at


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Insert/delete rows or columns AND rewrite formula "
                    "references, merges, filters, validations, tables, and "
                    "defined names to match.",
        epilog="Cannot shift: charts, pictures, addresses built with "
               "INDIRECT. See references/restructuring.md.")
    ap.add_argument("file", help="path to .xlsx file")
    ap.add_argument("--sheet", help="target sheet (default: active)")
    ap.add_argument("--out", required=True, help="output path")
    add_overwrite_flag(ap)
    ap.add_argument("--accept-loss", action="store_true",
                    help="save even though charts, pictures or similar parts will be lost")
    op = ap.add_mutually_exclusive_group(required=True)
    op.add_argument("--insert-rows", metavar="IDX[:N]")
    op.add_argument("--delete-rows", metavar="IDX[:N]")
    op.add_argument("--insert-cols", metavar="COL[:N]",
                    help="COL is a letter (B) or 1-based number")
    op.add_argument("--delete-cols", metavar="COL[:N]")
    args = ap.parse_args(argv)

    raw = (args.insert_rows or args.delete_rows
           or args.insert_cols or args.delete_cols)
    idx_s, _, n_s = raw.partition(":")
    n = int(n_s) if n_s else 1
    axis = "rows" if (args.insert_rows or args.delete_rows) else "cols"
    delete = bool(args.delete_rows or args.delete_cols)
    if axis == "cols" and idx_s.isalpha():
        idx = column_index_from_string(idx_s.upper())
    else:
        idx = int(idx_s)

    guard_output(args.file, args.out, args.overwrite)
    lost = lossy_parts(args.file)
    if lost and not args.accept_loss:
        stop("saving would drop or simplify: " + ", ".join(lost)
             + ". Nothing written. Edit in Excel, or add --accept-loss", 3)
    if idx < 1 or n < 1:
        stop("rows and columns start at 1 and the count is at least 1. Nothing written")
    # rich_text keeps a cell where only some words are bold or coloured
    wb = load_workbook(args.file, keep_vba=args.file.lower().endswith(".xlsm"), rich_text=True)
    ws = wb[args.sheet] if args.sheet else wb.active
    check_tables(wb, ws, axis, idx, n, delete)
    rewriter = RefRewriter(ws.title, axis, idx, n, delete, wb.sheetnames)
    report = {"ok": True, "sheet": ws.title, "axis": axis,
              "op": "delete" if delete else "insert", "index": idx, "count": n,
              "formulas": [], "merges": [], "tables": {}, "defined_names": {},
              "hyperlinks": [],
              "validations": [], "conditional_formats": [],
              "not_shifted": ["charts", "pictures"]}

    # 1. capture merge ranges (openpyxl does not move them), then unmerge
    old_merges = [str(r) for r in list(ws.merged_cells.ranges)]
    for rng in old_merges:
        ws.unmerge_cells(rng)

    # 2. structural move of cell values/styles/comments
    linked = {key: cell.coordinate for key, (cell, _) in _links(ws).items()}
    getattr(ws, f"{report['op']}_{axis}")(idx, n)

    # 3. links, then formulas everywhere
    _move_links(ws, linked, report)
    _rewrite_formulas(wb, ws, rewriter, report)

    # 4. merges back, shifted
    for rng in old_merges:
        new = shift_range(rng, axis, idx, n, delete)
        if new is None:
            report["merges"].append({"from": rng, "to": None})
        else:
            ws.merge_cells(new)
            if new != rng:
                report["merges"].append({"from": rng, "to": new})

    # 5. autofilter + freeze panes
    if ws.auto_filter.ref:
        old = ws.auto_filter.ref
        new = shift_filter(ws.auto_filter, axis, idx, n, delete)
        if new != old:
            report["autofilter"] = {"from": old, "to": new}
    if ws.freeze_panes:
        _shift_freeze_panes(ws, axis, idx, n, delete, report)

    # 6. data validations + conditional formatting applied ranges
    for dv in list(ws.data_validations.dataValidation):
        old = str(dv.sqref)
        parts = [shift_range(p, axis, idx, n, delete) for p in old.split()]
        parts = [p for p in parts if p]
        new = " ".join(parts) if parts else None
        if new != old:
            if new is None:
                ws.data_validations.dataValidation.remove(dv)
            else:
                dv.sqref = new
            report["validations"].append({"from": old, "to": new})
    new_cf = ConditionalFormattingList()
    for cf in ws.conditional_formatting:
        old = str(cf.sqref)
        parts = [shift_range(p, axis, idx, n, delete) for p in old.split()]
        parts = [p for p in parts if p]
        if not parts:
            report["conditional_formats"].append({"from": old, "to": None})
            continue
        new = " ".join(parts)
        for rule in cf.rules:
            new_cf.add(new, rule)
        if new != old:
            report["conditional_formats"].append({"from": old, "to": new})
    ws.conditional_formatting = new_cf

    # 7. native tables on the edited sheet
    for table in list(ws.tables.values()):
        old = table.ref
        new = shift_range(old, axis, idx, n, delete)
        if new != old:
            report["tables"][table.displayName] = {"from": old, "to": new}
            if new is None:
                del ws.tables[table.displayName]
            else:
                resize_table(ws, table, old, axis, idx, n, delete)
                table.ref = new
                table.sortState = None
                if table.autoFilter is not None and table.autoFilter.ref:
                    shift_filter(table.autoFilter, axis, idx, n, delete)

    # 8. print area, repeated title rows or columns, page breaks
    _shift_print(ws, axis, idx, n, delete, report)
    if rewriter.kept:
        report["not_shifted"] += sorted(rewriter.kept)
    for where in by_hand(wb):
        report["not_shifted"].append(f"INDIRECT in {where}; check it by hand")

    # 9. row heights / column widths
    if axis == "rows":
        shift_dimensions(ws.row_dimensions, idx, n, delete, is_row=True)
    else:
        shift_dimensions(ws.column_dimensions, idx, n, delete, is_row=False)

    out = args.out
    wb.save(out)
    report["output"] = out
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        sys.exit(1)
