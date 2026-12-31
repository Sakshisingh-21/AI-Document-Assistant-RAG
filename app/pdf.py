import re
import pymupdf as fitz
try:
    from fastapi import HTTPException
except ImportError:  # Offline runner uses Starlette without Pydantic.
    from starlette.exceptions import HTTPException


def validate(name, data):
    if (not re.fullmatch(r'[^\\/:*?"<>|\x00-\x1f\x7f]{1,150}\.pdf', name, re.I)
            or name.startswith((".", " ")) or ".." in name):
        raise HTTPException(400, "Use a simple PDF filename without paths.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Missing PDF signature.")


def parse(data):
    try:
        with fitz.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise HTTPException(422, "Unlock this encrypted PDF before uploading.")
            if len(pdf) > 300:
                raise HTTPException(413, "Split into PDFs of at most 300 pages.")
            pages = {}
            total = 0
            for i, page in enumerate(pdf, 1):
                text = " ".join(page.get_text("text", sort=True).split())
                if sum(c.isalnum() for c in text) >= 3 and text.count("\ufffd") < len(text) / 5:
                    total += len(text)
                    if total > 1500000:
                        raise HTTPException(413, "Too much text. Split this PDF.")
                    pages[i] = text
            if not pages:
                raise HTTPException(422, "No readable text. Run OCR on scanned pages first.")
            return len(pdf), pages
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Unreadable PDF. Repair it or try OCR.") from None


def chunks(pages, size, overlap):
    for page, text in pages.items():
        for start in range(0, len(text), size - overlap):
            yield page, text[start:start + size]
            if start + size >= len(text):
                break


def preview(data, page):
    with fitz.open(stream=data, filetype="pdf") as pdf:
        p = pdf[page - 1]
        scale = min(2, 1500 / max(1, p.rect.width, p.rect.height))
        return p.get_pixmap(matrix=fitz.Matrix(scale, scale), annots=False).tobytes("png")
