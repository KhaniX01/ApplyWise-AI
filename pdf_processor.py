from io import BytesIO
from pypdf import PdfReader
import re

def extract_pdf_pages(data: bytes):
    reader = PdfReader(BytesIO(data))
    if reader.is_encrypted:
        raise ValueError("Password-protected PDFs are not supported.")
    pages = []
    for page_no, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if text:
            pages.append({"page": page_no, "text": text})
    if not pages:
        raise ValueError("No selectable text found. Scanned PDFs need OCR before indexing.")
    return pages

def chunk_pages(pages, chunk_size=1000, overlap=150):
    chunks = []
    for page in pages:
        text = page["text"]
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            piece = text[start:end].strip()
            if piece:
                chunks.append({"text": piece, "page": page["page"]})
            if end == len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
