# MIT License. Added for this team; not part of the upstream skill.
"""Shared safety helpers: output guard, passwords, opening files, fonts."""
from __future__ import annotations

import json
import os
import sys
import unicodedata
from pathlib import Path

SETUP = ("This script needs the shared PDF environment. Run it with the Python path "
         "from the Setup section of SKILL.md.")
FONT_DIRS = ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu",
             "/usr/share/fonts/TTF", "/Library/Fonts", "C:/Windows/Fonts")


def stop(message, code=4):
    print(f"Error: {message}", file=sys.stderr)
    raise SystemExit(code)


def utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def add_overwrite_flag(parser):
    parser.add_argument("--overwrite", action="store_true",
                        help="Allow replacing an output file that already exists")


def guard_output(path, overwrite, inputs=()):
    """Stop before an existing file, or one of the inputs, would be replaced."""
    out = Path(path)
    for item in inputs:
        if item and out.exists() and Path(item).exists() and os.path.samefile(out, item):
            stop(f"the output is the same file as the input: {path}. Choose a new name.")
    if out.is_dir():
        stop(f"the output is a folder: {path}")
    if out.exists() and not overwrite:
        stop(f"the output already exists: {path}. Choose a new name, or pass "
             "--overwrite when it is your own earlier result.")
    if not out.parent.exists():
        stop(f"the folder does not exist: {out.parent}")


def add_password_flag(parser, flag="--password-file", text="the input"):
    parser.add_argument(flag, help=f"File whose first line is the password for {text}. "
                                   "Passwords are never taken on the command line.")


def read_password(path, env="PDF_PASSWORD"):
    """First line of the file, else the environment variable, else None."""
    if path:
        with open(path, encoding="utf-8") as fh:
            value = fh.readline().rstrip("\r\n")
        if not value:
            stop(f"the password file is empty: {path}")
        return value
    return os.environ.get(env) or None


def load_json(path):
    """The JSON in a file, or one clear line about what is wrong with it."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        stop(f"no such file: {path}")
    except ValueError as exc:
        stop(f"{path} is not valid JSON: {exc}")


def open_pdf(path, password=None, need=None, hint=None):
    """PdfReader for path. `need` names a permission for work that writes:
    'change', 'fill' or 'assemble'. An owner limit stops the work."""
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        stop(SETUP, 2)
    try:
        reader = PdfReader(path)
        if not reader.is_encrypted:
            len(reader.pages)
            return reader
        result = reader.decrypt(password or "")
    except FileNotFoundError:
        stop(f"no such file: {path}")
    except (PyPdfError, ValueError, KeyError) as exc:
        stop(f"this file cannot be read as a PDF: {path} ({exc})")
    if not result:
        stop(f"{path} is locked with a password"
             + (", and the password given is wrong. " if password else ". ")
             + (hint or "Put the password in a file and pass --password-file."), 3)
    if need and int(result) != 2:
        from pypdf.constants import UserAccessPermissions as Allow
        enough = {"fill": Allow.FILL_FORM_FIELDS | Allow.ADD_OR_MODIFY | Allow.MODIFY,
                  "assemble": Allow.ASSEMBLE_DOC | Allow.MODIFY,
                  "change": Allow.MODIFY}[need]
        if not int(reader.user_access_permissions or 0) & int(enough):
            stop(f"the owner of {path} does not allow this change. Ask for the owner "
                 "password or an unlocked copy.", 3)
    # what write_pdf needs to put the same lock on the result
    reader.lock = (password or "", bool(PdfReader(path).decrypt("")),
                   reader.user_access_permissions)
    return reader


def signature_count(reader):
    total = 0
    for field in (reader.get_fields() or {}).values():
        if str(field.get("/FT")) == "/Sig" and field.get("/V") is not None:
            total += 1
    return total


def guard_signed(reader, path, accept):
    count = signature_count(reader)
    if count and not accept:
        stop(f"{path} carries {count} digital signature(s). Any change makes them "
             "invalid. Ask the user first; then pass --accept-signature-loss.", 5)
    return count


def add_signature_flag(parser):
    parser.add_argument("--accept-signature-loss", action="store_true",
                        help="Go on although a digital signature becomes invalid")


def _plain(text):
    try:
        text.encode("cp1252")
        return True
    except UnicodeEncodeError:
        return False


def fonts_for(text):
    """(regular, bold, italic) font names that can show every character."""
    if _plain(text):
        return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"
    if any(unicodedata.bidirectional(c) in ("R", "AL", "AN") for c in text):
        stop("this text has Hebrew, Arabic or another script written from right to left. "
             "It would come out backwards here. Use Word or Acrobat for it. "
             "Nothing was written.", 3)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    base = next((d for d in FONT_DIRS if os.path.exists(f"{d}/DejaVuSans.ttf")), None)
    if not base:
        stop("the text has letters outside Western European, and the DejaVu Sans font "
             "is not installed")
    names = []
    for name, file in (("DejaVuSans", "DejaVuSans.ttf"),
                       ("DejaVuSans-Bold", "DejaVuSans-Bold.ttf"),
                       ("DejaVuSans-Oblique", "DejaVuSans-Oblique.ttf")):
        if os.path.exists(f"{base}/{file}"):
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, f"{base}/{file}"))
            names.append(name)
        else:
            names.append("DejaVuSans")
    known = pdfmetrics.getFont("DejaVuSans").face.charToGlyph
    lost = sorted({c for c in text if ord(c) > 32 and ord(c) not in known})
    if lost:
        stop("the font has no shape for: " + " ".join(lost[:12]) +
             ". Reword, or supply the text as a picture.")
    pdfmetrics.registerFontFamily("DejaVuSans", normal=names[0], bold=names[1],
                                  italic=names[2], boldItalic=names[1])
    return tuple(names)


def local_picture(path, base="."):
    """A picture on this computer that opens. No web addresses."""
    text = str(path)
    if "://" in text or text.startswith(("data:", "//")):
        stop(f"pictures must be files on this computer: {text}")
    full = Path(text) if os.path.isabs(text) else Path(base) / text
    if not full.is_file():
        stop(f"no such picture: {full}")
    try:
        from PIL import Image
        with Image.open(full) as img:
            img.verify()
    except Exception as exc:
        stop(f"this picture cannot be opened: {full} ({exc})")
    return str(full)


def _lock_like(writer, readers):
    """A locked input gives a locked result. Say so, or say that it is not."""
    locks = [r.lock for r in readers if getattr(r, "lock", None)]
    if not locks:
        return
    password, opens_freely, allowed = next((x for x in locks if not x[1]), locks[0])
    if not password:
        print("Warning: the input has owner limits (printing, copying, changing). They are "
              "NOT in the new file, because that needs the owner password.", file=sys.stderr)
        return
    limits = {} if allowed is None else {"permissions_flag": allowed}
    writer.encrypt(user_password="" if opens_freely else password,
                   owner_password=password, algorithm="AES-256", **limits)
    print("Note: the new file is locked with the password you gave, like the input.",
          file=sys.stderr)


def whole_copy(reader):
    """A writer that holds the complete document: pages, form fields, attachments,
    bookmarks, page labels and settings."""
    from pypdf import PdfWriter
    return PdfWriter(clone_from=reader)


def own_pages(writer):
    """Pages can share their text and resources. Give each page its own, so that a
    change to one page does not show up on another."""
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    seen = set()
    for page in writer.pages:
        own = DictionaryObject()
        for key, value in (page.get("/Resources") or DictionaryObject()).get_object().items():
            value = value.get_object()
            own[NameObject(key)] = (DictionaryObject(value) if type(value) is DictionaryObject
                                    else value)
        page[NameObject("/Resources")] = own
        raw = page.raw_get("/Contents") if "/Contents" in page else None
        if raw is None:
            continue
        if page.get_contents() is None:   # an empty (null) entry, which blank pages can share
            del page["/Contents"]
            continue
        refs = {getattr(r, "idnum", None) for r in
                [raw, *(raw.get_object() if isinstance(raw.get_object(), list) else [])]} - {None}
        if refs & seen:
            fresh = DecodedStreamObject()
            fresh.set_data(page.get_contents().get_data())
            page[NameObject("/Contents")] = writer._add_object(fresh.flate_encode())
        seen |= refs


def shown_size(page):
    """(width, height) of a page as a reader sees it, after its own turn."""
    box = page.mediabox
    size = float(box.width), float(box.height)
    return size[::-1] if page.rotation % 180 else size


def lay_on(page, mark, over=True):
    """Put a page-sized mark on a page as it is shown. On a turned page the mark is
    turned, and not the page, so links, fields and comments stay in place."""
    turn = page.rotation % 360
    left, low = float(page.mediabox.left), float(page.mediabox.bottom)
    if not turn and not left and not low:
        page.merge_page(mark, over=over)
        return
    right, top = float(page.mediabox.right), float(page.mediabox.top)
    page.merge_transformed_page(mark, {0: (1, 0, 0, 1, left, low),
                                       90: (0, 1, -1, 0, right, low),
                                       180: (-1, 0, 0, -1, right, top),
                                       270: (0, -1, 1, 0, left, top)}[turn], over=over)


def answered_fields(reader):
    """Names of form fields that hold an answer."""
    return sorted(str(name) for name, f in (reader.get_fields() or {}).items()
                  if str(f.get("/FT")) != "/Sig" and f.get("/V") not in (None, "", "/Off", []))


def add_form_flag(parser):
    parser.add_argument("--accept-form-loss", action="store_true",
                        help="Go on although form answers will be lost")


def attachments_of(reader):
    """[(name, bytes)] for every file attached to the document."""
    return [(str(name), bytes(data)) for name, found in reader.attachments.items()
            for data in (found if isinstance(found, list) else [found])]


def carry_files(writer, readers):
    """Attach the files of every input. Equal names get -2, -3 and so on."""
    used = set()
    for name, data in (item for r in readers for item in attachments_of(r)):
        stem, ext = os.path.splitext(name)
        free, n = name, 1
        while free in used:
            n += 1
            free = f"{stem}-{n}{ext}"
        used.add(free)
        writer.add_attachment(free, data)


def carry_info(writer, reader):
    """Keep title, author and the other properties of the input."""
    writer.add_metadata({k: str(v) for k, v in (reader.metadata or {}).items()
                         if v is not None and k not in ("/Producer", "/ModDate")})


def write_pdf(writer, path, readers=(), keep_lock=True, keep_info=True):
    """Write beside the target first, so a failure leaves no half file.

    `readers` are the inputs. Title and author come from the first one, and a
    locked input gives a locked result.
    """
    if readers and keep_info:
        carry_info(writer, readers[0])
    if readers and keep_lock:
        _lock_like(writer, readers)
    part = f"{path}.part"
    try:
        with open(part, "wb") as fh:
            writer.write(fh)
        os.replace(part, path)
    finally:
        if os.path.exists(part):
            os.unlink(part)


def _plain_error(kind, value, trace):
    if issubclass(kind, KeyboardInterrupt):
        return sys.__excepthook__(kind, value, trace)
    print(f"Error: {kind.__name__}: {value}", file=sys.stderr)


sys.excepthook = _plain_error      # one readable line; the exit code stays 1
