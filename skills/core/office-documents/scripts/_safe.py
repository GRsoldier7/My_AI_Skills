# MIT License. Added for this team; not part of the upstream skill.
"""Shared guards: never lose an original file, never change a code into a number."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from datetime import date, datetime


def stop(message: str, code: int = 1):
    """Print one JSON error line and leave. Nothing has been written."""
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False))
    sys.exit(code)


def add_overwrite_flag(parser):
    parser.add_argument("--overwrite", action="store_true",
                        help="allow writing over an existing file; when that "
                             "file is the input, its first version is kept "
                             "beside it as <name>.bak")


def guard_output(source, output, overwrite=False):
    """Check the output path before any work. Returns a backup path or None."""
    if not output:
        stop("give an output path; the input file is never changed by default")
    parent = os.path.dirname(os.path.abspath(output))
    if not os.path.isdir(parent):
        stop(f"folder does not exist: {parent}")
    if not os.path.exists(output):
        return None
    if not overwrite:
        stop(f"{output} already exists; choose a new name or add --overwrite")
    if source and os.path.exists(source) and os.path.samefile(source, output):
        backup = output + ".bak"
        if not os.path.exists(backup):
            shutil.copy2(source, backup)
        return backup
    return None


_INT = re.compile(r"-?(0|[1-9]\d{0,14})")          # 16+ digits lose precision
_DEC = re.compile(r"-?(0|[1-9]\d{0,14})\.\d{1,12}")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?")
_CODE = re.compile(r"0\d+")                         # ZIP, account, contract no.


def infer(text: str):
    """Typed value only when the text is plainly a number, date or true/false.

    Text stays text for leading zeros (00501), long digit strings, 1E5,
    1_000, nan, inf and +1. Those are codes far more often than amounts.
    """
    low = text.lower()
    if low in ("true", "false"):
        return low == "true"
    if _INT.fullmatch(text):
        return int(text)
    if _DEC.fullmatch(text):
        return float(text)
    try:
        if _DATE.fullmatch(text):
            return date.fromisoformat(text)
        if _STAMP.fullmatch(text):
            return datetime.fromisoformat(text)
    except ValueError:
        pass
    return text


def looks_like_code(text: str) -> bool:
    """True for digit strings that a number would damage."""
    return bool(_CODE.fullmatch(text)) or (text.isdigit() and len(text) > 15)


def lossy_parts(path: str) -> list[str]:
    """Workbook parts that a load and save with openpyxl drops or simplifies."""
    import zipfile
    kinds = (("xl/charts/", "charts"), ("xl/media/", "pictures"),
             ("xl/pivotTables/", "pivot tables"), ("xl/slicers/", "slicers"),
             ("xl/vbaProject.bin", "macros"), ("xl/threadedComments/", "threaded comments"),
             ("xl/ctrlProps/", "form controls"), ("xl/timelines/", "timelines"),
             ("xl/connections.xml", "data connections"), ("xl/queryTables/", "data connections"),
             ("xl/model/", "data model"), ("xl/embeddings/", "embedded files"),
             ("xl/richData/", "pictures in cells or linked data types"))
    extensions = ((b"CCE6A557-97BC-4B89-ADB6-D9C93CAAB3DF",
                   "dropdowns or input rules that use another sheet"),
                  (b"78C0D931-6437-407D-A8EE-F0AAD7539E65", "newer conditional formats"),
                  (b"05C60535-1F16-4FD2-B633-F4F36F0B64E0", "sparklines"))
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        found = {label for prefix, label in kinds
                 if any(n.startswith(prefix) for n in names)}
        for n in names:
            if n.startswith("xl/drawings/drawing") and re.search(
                    rb"<xdr:(sp|cxnSp|grpSp)[ >]|/diagram", zf.read(n)):
                found.add("shapes and text boxes")
            if n.startswith("xl/worksheets/") and n.endswith(".xml"):
                upper = zf.read(n).upper()
                found |= {label for mark, label in extensions if mark in upper}
            if n == "xl/metadata.xml" and b"XLDAPR" in zf.read(n):
                found.add("formulas that spill over several cells")
    return sorted(found)


def scan_text(package, find):
    """Look for text in every XML part of an Office file, also the hidden ones.

    `find` gets a text and returns how many hits it has. Text split over
    several runs is joined per paragraph first. Returns {part name: hits}.
    """
    import zipfile
    from lxml import etree
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    local = lambda e: e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""
    hits = {}
    with zipfile.ZipFile(package) as zf:
        for name in zf.namelist():
            if not name.endswith((".xml", ".rels")):
                continue
            try:
                root = etree.fromstring(zf.read(name), parser)
            except etree.XMLSyntaxError:
                continue
            n, pieces = 0, {}
            for el in root.iter():
                for label in ("descr", "title", "tooltip"):      # alt text
                    n += find(el.get(label) or "")
                if name.endswith(".rels"):
                    n += find(el.get("Target") or "")
                    continue
                if not el.text or not el.text.strip() and local(el) not in ("t", "delText"):
                    continue
                if local(el) in ("t", "delText"):
                    para = next((a for a in el.iterancestors() if local(a) == "p"), el)
                    pieces.setdefault(para, []).append(el.text)
                else:
                    n += find(el.text)
            n += sum(find("".join(p)) for p in pieces.values())
            if n:
                hits[name] = n
    return hits


def left_behind(package, old, new):
    """Where the old text still is after a replace, not counting it inside the new text."""
    inside = bool(new) and old in new          # "Acme" -> "Acme LLC"
    return scan_text(package, lambda s: (s.replace(new, "\0") if inside else s).count(old))


def _plain_error(kind, value, trace):
    if issubclass(kind, KeyboardInterrupt):
        return sys.__excepthook__(kind, value, trace)
    print(json.dumps({"ok": False, "error": f"{kind.__name__}: {value}"}, ensure_ascii=False))


sys.excepthook = _plain_error      # one readable line; the exit code stays 1
