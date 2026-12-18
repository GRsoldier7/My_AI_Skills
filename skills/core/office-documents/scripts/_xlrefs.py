# MIT License. Added for this team; not part of the upstream skill.
"""Every place in a workbook that holds a cell reference, not only the cells.

A rename or a row shift that misses one place leaves a formula that reads the
wrong cell and looks fine. Used by xlsx_edit.py and xlsx_restructure.py.
"""
from __future__ import annotations

import re

from openpyxl.utils import column_index_from_string, range_boundaries
from openpyxl.worksheet.formula import ArrayFormula

TEXT = re.compile(r'("(?:[^"]|"")*")')
PREFIX = re.compile(
    r"'(?P<quoted>(?:[^']|'')+)'!"
    r"|(?<![\w.\]'])(?P<plain>[^\W\d][\w.]*(?::[^\W\d][\w.]*)?)!")


def rewrite_all(wb, change, look=None):
    """Run change(text, home sheet title) on each formula. Returns what changed.
    With look(text, sheet, place), only report each formula and change nothing."""
    log = []
    if look is not None:
        def change(text, sheet):
            return text

    def one(owner, attr, sheet, where):
        old = getattr(owner, attr, None)
        if not isinstance(old, str) or not old:
            return
        if look is not None:
            look(old, sheet, where)
        new = change(old, sheet)
        if new != old:
            setattr(owner, attr, new)
            log.append({"sheet": sheet, "cell": where, "from": old, "to": new})

    for ws in wb.worksheets:
        title = ws.title
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, ArrayFormula):
                    one(cell.value, "text", title, cell.coordinate)
                elif isinstance(cell.value, str) and cell.data_type == "f":
                    one(cell, "value", title, cell.coordinate)
                link = getattr(cell, "hyperlink", None)
                if link is not None and link.location:
                    one(link, "location", title, f"link in {cell.coordinate}")
        for dv in ws.data_validations.dataValidation:
            if dv.type not in (None, "none"):
                one(dv, "formula1", title, f"dropdown or rule on {dv.sqref}")
                one(dv, "formula2", title, f"dropdown or rule on {dv.sqref}")
        for cf in ws.conditional_formatting:
            for rule in cf.rules:
                where = f"conditional format on {cf.sqref}"
                for i, old in enumerate(rule.formula or []):
                    if look is not None:
                        look(old, title, where)
                    new = change(old, title)
                    if new != old:
                        rule.formula[i] = new
                        log.append({"sheet": title, "cell": where, "from": old, "to": new})
                for scale in (rule.colorScale, rule.dataBar, rule.iconSet):
                    for point in (scale.cfvo if scale is not None else ()):
                        if point.type == "formula":
                            one(point, "val", title, where)
        for table in ws.tables.values():
            for col in table.tableColumns:
                for part in (col.calculatedColumnFormula, col.totalsRowFormula):
                    if part is not None:
                        one(part, "attr_text", title,
                            f"table {table.displayName}, column {col.name}")
        for name, item in ws.defined_names.items():
            one(item, "attr_text", title, f"name {name} (this sheet only)")
    for name, item in wb.defined_names.items():
        one(item, "attr_text", wb.worksheets[0].title, f"name {name}")
    return log


def by_hand(wb, word=""):
    """Cells whose formula builds an address from text. No script can follow those."""
    out = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                text = cell.value.text if isinstance(cell.value, ArrayFormula) else cell.value
                if isinstance(text, str) and re.search(r"\bINDIRECT\s*\(", text, re.I) \
                        and word.lower() in text.lower():
                    out.append(f"{ws.title}!{cell.coordinate}")
    return out


BRACKETS = re.compile(
    r"(?P<table>[^\W\d][\w.]*)?(?P<inner>\[(?:[^\[\]']|'.|\[(?:[^\[\]']|'.)*\])*\])")


def column_users(wb, ws, table, columns):
    """[(sheet, place, column)] for each formula, rule or name that reads one of these
    columns of the table by name, such as Sales[Qty] or [@Qty]."""
    wanted = {c.casefold(): c for c in columns}
    left, top, right, bottom = range_boundaries(table.ref)
    found = []

    def look(text, sheet, place):
        at = re.fullmatch(r"([A-Z]+)(\d+)", place)
        inside = sheet == ws.title and (
            place.startswith(f"table {table.displayName},") or at is not None
            and left <= column_index_from_string(at[1]) <= right and top <= int(at[2]) <= bottom)
        for piece in TEXT.split(text)[::2]:
            for m in BRACKETS.finditer(piece):
                owner = m["table"]
                if owner.casefold() != table.displayName.casefold() if owner else not inside:
                    continue
                inner = m["inner"][1:-1].lstrip("@")
                parts = re.findall(r"\[((?:[^\[\]']|'.)*)\]", inner) or [inner]
                for part in parts:
                    name = re.sub(r"'(.)", r"\1", part).strip().casefold()
                    if name in wanted:
                        found.append((sheet, place, wanted[name]))

    rewrite_all(wb, None, look)
    return found


def broken_ref(text):
    """A reference with a part missing. In a shell, "..$B$2.." in double quotes loses it."""
    bare = re.sub(r"'(?:[^']|'')+'!", "_!", "0".join(TEXT.split(text)[::2]))
    bare = re.sub(r"\s*:\s*", ":", re.sub(r"#[A-Z0-9/]+[!?]", "0", bare))
    while re.search(r"\[[^\[\]]*\]", bare):
        bare = re.sub(r"\[[^\[\]]*\]", "_", bare)
    return bool(re.search(r"(?<![\w)}'#]):|:(?![\w$'({])|!(?![\w$(])", bare)
                or re.search(r"[-+*/^&=<>]\s*(?:[*/^&,)]|$)|[-+*/^&(,]\s*[=<>]"
                             r"|[(,]\s*[*/^&]", bare.strip()))


def table_users(wb, name):
    """[(sheet, place)] for each formula, rule or name that reads the table in any way."""
    word, found = re.compile(rf"(?<![\w.]){re.escape(name)}(?![\w.(!])", re.I), []

    def look(text, sheet, place):
        if any(word.search(re.sub(r"'(?:[^']|'')+'!", "_!", p)) for p in TEXT.split(text)[::2]):
            found.append((sheet, place))

    rewrite_all(wb, None, look)
    return found


def rename_in(text, old, new, sheets):
    """Point references at the new sheet name. Text in quotes stays as it is."""
    known = {s.casefold() for s in sheets} | {old.casefold()}

    def swap(m):
        raw = m.group("quoted")
        name = raw.replace("''", "'") if raw is not None else m.group("plain")
        if "[" in name:                        # a sheet in another workbook
            return m.group(0)
        parts, lead = name.split(":"), ""
        if len(parts) == 2 and raw is None and parts[0].casefold() not in known:
            lead, parts = parts[0] + ":", parts[1:]         # B2:Data!C3
        fixed = [new if p.casefold() == old.casefold() else p for p in parts]
        if fixed == parts:
            return m.group(0)
        name = ":".join(fixed)
        plain = all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", p)
                    and not re.fullmatch(r"[A-Za-z]{1,3}\d+|[Rr]\d*[Cc]?\d*|[Cc]\d*", p)
                    for p in fixed)
        return lead + (name if plain else "'" + name.replace("'", "''") + "'") + "!"

    return "".join(piece if i % 2 else PREFIX.sub(swap, piece)
                   for i, piece in enumerate(TEXT.split(text)))
