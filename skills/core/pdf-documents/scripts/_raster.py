# MIT License, Copyright (c) 2026 Nous Research. Changed for this team, see CREDITS.md.
"""Draw PDF pages as pictures with pypdfium2. Not a command."""
from __future__ import annotations

from _pdfsafe import SETUP, stop

MAX_PIXELS = 40_000_000


def rasterize_page(pdf_path: str, page: int, dpi: int = 150, password: str | None = None):
    """One 1-based page as a Pillow picture. ValueError when the page does not exist."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        stop(SETUP, 2)
    doc = pdfium.PdfDocument(pdf_path, password=password)
    try:
        if not 1 <= page <= len(doc):
            raise ValueError(f"page {page} out of range 1-{len(doc)}")
        if doc.get_formtype():
            doc.init_forms()
        leaf = doc[page - 1]
        scale = dpi / 72.0
        width, height = leaf.get_size()
        if width * height * scale * scale > MAX_PIXELS:
            stop(f"page {page} would be larger than {MAX_PIXELS // 1_000_000} million "
                 "pixels; use a lower --dpi")
        return leaf.render(scale=scale).to_pil().convert("RGB")
    finally:
        doc.close()
