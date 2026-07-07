"""
ocr_utils.py
Extra input formats beyond native-text PDF:

  - Word documents (.docx)      -> python-docx, direct text extraction
  - Scanned / image-only PDFs   -> rasterize pages (pdf2image) + OCR (Tesseract)
  - Handwritten notes / photos  -> OCR directly (Tesseract), with image
                                    pre-processing tuned for handwriting

SYSTEM DEPENDENCIES (not installable via pip — see README):
  - tesseract-ocr   (the OCR engine itself)
  - poppler-utils   (provides `pdftoppm`, used by pdf2image)

Both are free/open-source and standard apt/brew packages.
"""

from __future__ import annotations
import io
from typing import List

from PIL import Image, ImageOps, ImageFilter
import pytesseract
import docx  # python-docx


# ---------------------------------------------------------------------
# Word documents
# ---------------------------------------------------------------------
def extract_text_from_docx(file_bytes: bytes) -> str:
    """Pull paragraph + table text out of a .docx file, in reading order."""
    document = docx.Document(io.BytesIO(file_bytes))
    parts: List[str] = []

    for para in document.paragraphs:
        if para.text.strip():
            parts.append(para.text.strip())

    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    return "\n".join(parts)


# ---------------------------------------------------------------------
# OCR (scanned PDFs + handwritten / photographed pages)
# ---------------------------------------------------------------------
def _preprocess_for_ocr(image: Image.Image, handwritten: bool = False) -> Image.Image:
    """
    Light preprocessing to help Tesseract: grayscale, autocontrast, and
    (for handwriting) a slight blur to smooth pen strokes plus a higher
    upscale, since handwriting recognition is much more sensitive to
    resolution and noise than printed text.
    """
    image = image.convert("L")  # grayscale
    image = ImageOps.autocontrast(image)

    if handwritten:
        # Upscale — Tesseract does noticeably better on handwriting at
        # higher effective DPI.
        w, h = image.size
        image = image.resize((int(w * 1.6), int(h * 1.6)), Image.LANCZOS)
        image = image.filter(ImageFilter.MedianFilter(size=3))

    return image


def ocr_image(image_bytes: bytes, handwritten: bool = False) -> str:
    """OCR a single image (photo of a page, screenshot, scanned page, etc.)."""
    image = Image.open(io.BytesIO(image_bytes))
    image = _preprocess_for_ocr(image, handwritten=handwritten)

    # PSM 6 = "assume a single uniform block of text" — a reasonable default
    # for both printed and handwritten pages. Tesseract's handwriting
    # accuracy is inherently limited compared to printed text; this is a
    # best-effort transcription, not a guarantee.
    config = "--psm 6"
    return pytesseract.image_to_string(image, config=config)


def ocr_scanned_pdf(file_bytes: bytes, handwritten: bool = False, max_pages: int = 20) -> str:
    """
    Rasterize each page of a PDF and OCR it. Used as a fallback when
    normal text extraction (pypdf) returns little or no text, which
    usually means the PDF is a scan or a photo-per-page document.
    """
    from pdf2image import convert_from_bytes

    images = convert_from_bytes(file_bytes, dpi=300)
    texts = []
    for page_image in images[:max_pages]:
        buf = io.BytesIO()
        page_image.save(buf, format="PNG")
        texts.append(ocr_image(buf.getvalue(), handwritten=handwritten))
    return "\n".join(texts)


def looks_like_scan(extracted_text: str, min_chars: int = 60) -> bool:
    """Heuristic: if normal PDF text extraction returned almost nothing,
    it's very likely a scanned/image-only PDF that needs OCR instead."""
    return len((extracted_text or "").strip()) < min_chars
