#!/usr/bin/env python3
# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Edit an .xlsx workbook and save the result to --out.

Operations (repeatable where noted, applied in the order listed below):
  --rename-sheet OLD:NEW        rename a sheet
  --copy-sheet SRC:NEW          duplicate a sheet under a new name
  --set CELL=VALUE              repeatable; type-inferred (int, float, bool,
                                ISO date, else string). '=...' sets a formula.
                                On a table heading it renames the column too.
  --append ROWJSON              repeatable; JSON array appended as a row
  --add-table NAME:RANGE[:STYLE]  create a native Excel table (ListObject)
  --table-append NAME=ROWJSON   append a row inside a table, auto-extending
                                the table's range (repeatable)
  --list-tables                 print tables on the target sheet and exit
  --define-name NAME=REF        workbook-scope defined name, e.g.
                                'Rates=Data!$B$2:$B$9' (repeatable). Use single
                                quotes: in double quotes the shell eats $B.
  --delete-name NAME            remove a defined name (repeatable)
  --hyperlink CELL=URL[|TEXT]   set a hyperlink (optional display text)
  --note CELL=TEXT[|AUTHOR]     set a cell note/comment (repeatable)
  --clear-note CELL             remove a cell note (repeatable)
  --protect                     turn on sheet protection; combine with
                                --unlock RANGE. A signal, not security.
  --recalc                      set fullCalcOnLoad so Excel/LibreOffice
                                recomputes all formulas on next open

Rows and columns are inserted or deleted only by xlsx_restructure.py, which
also rewrites every formula that points at the moved cells.

Usage:
  xlsx_edit.py book.xlsx --sheet Data --set B2=42 --set C2=2026-01-01 \
      --set "D2==SUM(B2:C2)" --recalc
  xlsx_edit.py book.xlsx --sheet Data --append '["Widget", 9.99, true]'
  xlsx_edit.py book.xlsx --rename-sheet Data:Main --copy-sheet Main:Backup --out new.xlsx
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from copy import deepcopy

from openpyxl import load_workbook

from _safe import add_overwrite_flag, guard_output, infer, lossy_parts, stop
from _xlrefs import PREFIX, TEXT, broken_ref, by_hand, column_users, rename_in, rewrite_all
from openpyxl.comments import Comment
from openpyxl.styles import Protection
from openpyxl.utils import get_column_letter, range_boundaries
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.table import Table, TableStyleInfo


def add_table(ws, spec):
    parts = spec.split(":")
    if len(parts) < 3:
        raise ValueError("--add-table needs NAME:RANGE like Sales:A1:C9")
    name = parts[0]
    rng = ":".join(parts[1:3])
    style = parts[3] if len(parts) > 3 else "TableStyleMedium9"
    table = Table(displayName=name, ref=rng)
    table.tableStyleInfo = TableStyleInfo(name=style, showRowStripes=True)
    ws.add_table(table)


def free_title(wb, new, old=None):
    """Stop instead of letting openpyxl pick another name on its own."""
    if not new or len(new) > 31 or any(c in new for c in "[]:*?/\\") \
            or new[0] == "'" or new[-1] == "'":
        stop(f"{new!r} is not a valid sheet name (1 to 31 characters, none of []:*?/\\). "
             f"Nothing written")
    if any(s.casefold() == new.casefold() and s != old for s in wb.sheetnames):
        stop(f"a sheet named {new!r} exists already. Nothing written")


def rename_sheet(wb, old, new, warnings):
    ws = wb[old]
    free_title(wb, new, old)
    sheets = list(wb.sheetnames)
    # Through another name first: a change of capitals only would become "Name1".
    ws.title = next(t for t in (f"tmp{i}" for i in range(9999)) if t not in wb.sheetnames)
    ws.title = new
    if ws.title != new:
        stop(f"the sheet could not be named {new!r}. Nothing written")
    moved = rewrite_all(wb, lambda text, home: rename_in(text, old, new, sheets))
    left = by_hand(wb, old)
    if left:
        warnings.append(f"INDIRECT formulas name the old sheet as text; change them by hand: "
                        f"{', '.join(left[:20])}")
    return len(moved)


def copy_sheet(wb, src, new, warnings):
    free_title(wb, new)
    ws = wb[src]
    twin = wb.copy_worksheet(ws)
    twin.title = new
    for dv in ws.data_validations.dataValidation:
        twin.add_data_validation(deepcopy(dv))
    for cf in ws.conditional_formatting:
        for rule in cf.rules:
            twin.conditional_formatting.add(str(cf.sqref), deepcopy(rule))
    twin.freeze_panes = ws.freeze_panes
    twin.auto_filter = deepcopy(ws.auto_filter)
    twin.protection = deepcopy(ws.protection)
    if ws.print_area:
        twin.print_area = [str(area) for area in ws._print_area.ranges]
    for part in ("HeaderFooter", "row_breaks", "col_breaks"):
        setattr(twin, part, deepcopy(getattr(ws, part)))
    for key in ("showGridLines", "showRowColHeaders", "showZeros", "rightToLeft", "zoomScale",
                "zoomScaleNormal", "view"):
        setattr(twin.sheet_view, key, getattr(ws.sheet_view, key))
    twin.print_title_rows, twin.print_title_cols = ws.print_title_rows, ws.print_title_cols
    if ws.tables:
        warnings.append(f"the copy {new!r} has the cells of table {', '.join(ws.tables)}, but "
                        f"they are plain cells there. Add one with --add-table")
    if ws.defined_names:
        warnings.append(f"names that belong to {src!r} only are not copied: "
                        f"{', '.join(ws.defined_names)}")
    own = (src, "'" + src.replace("'", "''") + "'")
    for row in twin.iter_rows():
        if any(isinstance(c.value, str) and c.data_type == "f"
               and any(n + "!" in c.value for n in own) for c in row):
            warnings.append(f"some formulas in {new!r} still read from {src!r} by name")
            break


def heading_table(ws, cell):
    """The table whose heading row holds this cell, or None."""
    for table in ws.tables.values():
        left, top, right, _ = range_boundaries(table.ref)
        if table.headerRowCount != 0 and cell.row == top and left <= cell.column <= right:
            return table
    return None


def rename_column(wb, ws, table, cell, text):
    """A table keeps its own list of column names. Excel repairs a file that disagrees."""
    if not text.strip() or "\n" in text or text.startswith("="):
        stop(f"{cell.coordinate} is a heading of table {table.displayName}. It needs plain "
             f"text on one line. Nothing written")
    left = range_boundaries(table.ref)[0]
    column = table.tableColumns[cell.column - left]
    if any(c is not column and c.name.casefold() == text.casefold()
           for c in table.tableColumns):
        stop(f"table {table.displayName} has a column {text!r} already. Nothing written")
    users = [] if column.name.casefold() == text.casefold() else \
        column_users(wb, ws, table, [column.name])
    if users:
        stop(f"{users[0][0]}!{users[0][1]} uses column {column.name!r} of table "
             f"{table.displayName} by name ({len(users)} in all). Nothing written. "
             f"Change that formula first", 3)
    column.name = cell.value = text


def set_cell(wb, ws, coord, raw):
    cell, formula = ws[coord], raw.startswith("=")
    if formula and broken_ref(raw):
        stop(f"{coord}: part of a reference is missing in {raw!r}. In a shell, put the whole "
             f"text in single quotes when it has a $. Nothing written")
    table = heading_table(ws, cell)
    if table is not None:
        rename_column(wb, ws, table, cell, raw)
    else:
        ws[coord] = raw if formula else infer(raw)


def check_name(wb, name, ref):
    """Stop before a defined name that Excel cannot read. Returns the clean reference."""
    ref = ref.strip().removeprefix("=")
    if not re.fullmatch(r"[^\W\d][\w.]{0,254}|\\[\w.]*", name) \
            or re.fullmatch(r"[A-Za-z]{1,3}\d+|[RrCc]|[Rr]\d+[Cc]\d+", name):
        stop(f"{name!r} is not a valid name (a letter first, no spaces, not like a cell "
             f"address). Nothing written")
    cells = re.compile(r"\$?[A-Za-z]{1,3}\$?\d+(:\$?[A-Za-z]{1,3}\$?\d+)?"
                       r"(?![\w$]|:(?!'|[^\W\d][\w.]*[(!]))"
                       r"|\$?[A-Za-z]{1,3}:\$?[A-Za-z]{1,3}(?![\w:$])|\$?\d+:\$?\d+(?![\w:$])")
    sheets, seen = {s.casefold() for s in wb.sheetnames}, False
    bad = not ref or broken_ref(ref)
    for piece in TEXT.split(ref)[::2]:
        for m in PREFIX.finditer(piece):
            seen = True
            sheet = m["plain"] or m["quoted"].replace("''", "'")
            if "[" not in sheet and any(s.casefold() not in sheets for s in sheet.split(":")):
                stop(f"{name}: there is no sheet {sheet!r}. Nothing written")
            bad = bad or not cells.match(piece, m.end())
    if not seen and not bad:
        known = {n.casefold() for n in wb.defined_names} | {
            t.casefold() for s in wb.worksheets for t in s.tables}
        words = re.findall(r"(?<![\w.$])[^\W\d][\w.]*", "".join(TEXT.split(ref)[::2]))
        sums = re.search(r"[-+*/^&]", ref) and "$" not in ref and all(
            w.casefold() in known | {"true", "false"} for w in words)
        bad = not (sums or re.fullmatch(r"[-+]?\d+(\.\d+)?%?|\"[^\"]*\"|TRUE|FALSE|\{.*\}", ref, re.I)
                   or "(" in ref or ref.split("[")[0].casefold() in known)
    if bad:
        stop(f"{name}: {ref!r} is not a complete reference such as Data!$B$2:$B$9. In a "
             f"shell, put it in single quotes, or $B is lost. Nothing written")
    return ref


def table_append(ws, name, row_values, warnings):
    table = ws.tables[name]
    min_col, min_row, max_col, max_row = range_boundaries(table.ref)
    new_row = max_row + 1
    if len(row_values) > max_col - min_col + 1:
        stop(f"table {name} has {max_col - min_col + 1} columns, the row has "
             f"{len(row_values)} values. Nothing written")
    below = [c.coordinate for c in next(ws.iter_rows(new_row, new_row, min_col, max_col))
             if c.value is not None]
    if table.totalsRowCount or below:
        stop(f"the row under table {name} is in use ({below[0] if below else 'total row'}). "
             f"Nothing written. Insert a row there with xlsx_restructure.py first")
    empty = [c.name for c in table.tableColumns][len(row_values):]
    if empty:
        warnings.append(f"the new row in table {name} has no value for: {', '.join(empty)}")
    for offset, value in enumerate(row_values):
        ws.cell(row=new_row, column=min_col + offset, value=value)
    table.ref = (f"{get_column_letter(min_col)}{min_row}:"
                 f"{get_column_letter(max_col)}{new_row}")
    if table.autoFilter is not None:
        table.autoFilter.ref = table.ref


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Edit an existing .xlsx workbook.",
        epilog="Insert or delete rows and columns with xlsx_restructure.py.")
    ap.add_argument("file", help="path to .xlsx file")
    ap.add_argument("--sheet", help="target sheet (default: active)")
    ap.add_argument("--out", help="output path (required for any change)")
    add_overwrite_flag(ap)
    ap.add_argument("--accept-loss", action="store_true",
                    help="save even though charts, pictures, pivot tables or "
                    "similar parts will be dropped or simplified")
    ap.add_argument("--rename-sheet", action="append", default=[],
                    metavar="OLD:NEW")
    ap.add_argument("--copy-sheet", action="append", default=[],
                    metavar="SRC:NEW")
    ap.add_argument("--set", action="append", default=[], metavar="CELL=VALUE")
    ap.add_argument("--append", action="append", default=[], metavar="ROWJSON")
    ap.add_argument("--add-table", action="append", default=[],
                    metavar="NAME:RANGE[:STYLE]")
    ap.add_argument("--table-append", action="append", default=[],
                    metavar="NAME=ROWJSON")
    ap.add_argument("--list-tables", action="store_true",
                    help="print tables on the target sheet and exit")
    ap.add_argument("--define-name", action="append", default=[],
                    metavar="NAME=REF")
    ap.add_argument("--delete-name", action="append", default=[],
                    metavar="NAME")
    ap.add_argument("--hyperlink", action="append", default=[],
                    metavar="CELL=URL[|TEXT]")
    ap.add_argument("--note", action="append", default=[],
                    metavar="CELL=TEXT[|AUTHOR]")
    ap.add_argument("--clear-note", action="append", default=[],
                    metavar="CELL")
    ap.add_argument("--protect", action="store_true",
                    help="protect the target sheet (integrity signal only, "
                    "NOT security)")
    ap.add_argument("--unlock", action="append", default=[], metavar="RANGE",
                    help="cell range left editable under --protect")
    ap.add_argument("--recalc", action="store_true",
                    help="force full recalculation when the file is opened")
    args = ap.parse_args(argv)

    if not args.list_tables:
        guard_output(args.file, args.out, args.overwrite)
        lost = lossy_parts(args.file)
        if lost and not args.accept_loss:
            stop("saving would drop or simplify: " + ", ".join(lost)
                 + ". Nothing written. Edit in Excel, or add --accept-loss", 3)
    # rich_text keeps a cell where only some words are bold or coloured
    wb = load_workbook(args.file, keep_vba=args.file.lower().endswith(".xlsm"), rich_text=True)
    changes, warnings = [], []

    for pair in args.rename_sheet:
        old, new = pair.split(":", 1)
        count = rename_sheet(wb, old, new, warnings)
        changes.append(f"rename {old}->{new} ({count} references updated)")
    for pair in args.copy_sheet:
        src, new = pair.split(":", 1)
        copy_sheet(wb, src, new, warnings)
        changes.append(f"copy {src}->{new}")

    ws = wb[args.sheet] if args.sheet else wb.active

    if args.list_tables:
        print(json.dumps({"ok": True, "sheet": ws.title,
                          "tables": {t.displayName: {
                              "ref": t.ref,
                              "style": t.tableStyleInfo.name
                              if t.tableStyleInfo else None}
                              for t in ws.tables.values()}},
                         ensure_ascii=False))
        return 0

    for assignment in args.set:
        coord, raw = assignment.split("=", 1)
        set_cell(wb, ws, coord, raw)
        changes.append(f"set {coord}")
    for row_json in args.append:
        ws.append(json.loads(row_json))
        changes.append(f"append row {ws.max_row}")

    for spec in args.add_table:
        add_table(ws, spec)
        changes.append(f"add_table {spec.split(':')[0]}")
    for spec in args.table_append:
        name, row_json = spec.split("=", 1)
        table_append(ws, name, json.loads(row_json), warnings)
        changes.append(f"table_append {name} -> {ws.tables[name].ref}")

    for spec in args.define_name:
        name, ref = spec.split("=", 1)
        ref = check_name(wb, name, ref)
        wb.defined_names[name] = DefinedName(name, attr_text=ref)
        changes.append(f"define_name {name} = {ref}")
    for name in args.delete_name:
        del wb.defined_names[name]
        changes.append(f"delete_name {name}")

    for spec in args.hyperlink:
        coord, rest = spec.split("=", 1)
        url, _, text = rest.partition("|")
        cell = ws[coord]
        cell.hyperlink = url
        if text and heading_table(ws, cell) is not None:
            rename_column(wb, ws, heading_table(ws, cell), cell, text)
        elif text or cell.value is None:
            cell.value = text or url
        cell.style = "Hyperlink"
        changes.append(f"hyperlink {coord}")
    for spec in args.note:
        coord, rest = spec.split("=", 1)
        text, _, author = rest.partition("|")
        ws[coord].comment = Comment(text, author or "Reviewer")
        changes.append(f"note {coord}")
    for coord in args.clear_note:
        ws[coord].comment = None
        changes.append(f"clear_note {coord}")

    if args.protect:
        for rng in args.unlock:
            for row in ws[rng]:
                for cell in row:
                    cell.protection = Protection(locked=False)
        ws.protection.sheet = True
        changes.append(f"protect {ws.title}"
                       + (f" (unlocked {len(args.unlock)} ranges)"
                          if args.unlock else ""))

    if args.recalc:
        wb.calculation.fullCalcOnLoad = True
        changes.append("fullCalcOnLoad")

    out = args.out
    wb.save(out)
    print(json.dumps({"ok": True, "output": out, "sheet": ws.title,
                      "changes": changes, "warnings": warnings}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        sys.exit(1)
