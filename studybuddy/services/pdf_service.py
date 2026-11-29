"""Reads text from an uploaded PDF."""
from pypdf import PdfReader

MAX_CHARS = 40000


def extract_text(file_stream):
    try:
        reader = PdfReader(file_stream)
        pages = [(page.extract_text() or "") for page in reader.pages]
    except Exception:
        raise ValueError("Could not read this PDF. Try another file.")
    text = "\n".join(pages).strip()
    if len(text) < 50:
        raise ValueError("No readable text found. Scanned or image-only PDFs are not supported yet.")
    return text[:MAX_CHARS]
