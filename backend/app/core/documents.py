"""Small helpers for uploaded documents, shared by the Purchase (KYC) and Claim services.

- FILE_TYPES:   which files we accept, with the first bytes a real file of that type starts with ("magic number"),
                so a renamed .exe cannot pretend to be a PDF.
- is_allowed(): checks the declared type AND the first bytes.
- pdf_text():   the text inside a PDF (empty for a scanned PDF: there is no OCR).
"""
import io

from pypdf import PdfReader

# content type -> (extension used on disk, first bytes of a real file)
FILE_TYPES = {"application/pdf": (".pdf", b"%PDF"), "image/jpeg": (".jpg", b"\xff\xd8"),
              "image/png": (".png", b"\x89PNG")}


def is_allowed(content_type: str | None, content: bytes) -> bool:
    allowed = FILE_TYPES.get(content_type or "")
    return bool(allowed) and content.startswith(allowed[1])


def extension(content_type: str) -> str:
    return FILE_TYPES[content_type][0]


def pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:  # corrupt PDF: treated like a PDF without text
        return ""
