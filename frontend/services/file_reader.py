"""Extracts text from uploads."""
import io
import json
from pathlib import Path
import config

TYPES = ["txt", "pdf", "docx", "csv", "json"]


def extract_text(name, data):
    ext = Path(name).suffix.lower().lstrip(".")
    if ext not in TYPES:
        raise ValueError("Unsupported file type.")
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:
        raise ValueError(f"File is larger than {config.MAX_FILE_MB} MB.")
    try:
        if ext == "pdf":
            from pypdf import PdfReader
            text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
        elif ext == "docx":
            from docx import Document
            doc = Document(io.BytesIO(data))
            cells = [c.text for t in doc.tables for row in t.rows for c in row.cells]
            text = "\n".join([p.text for p in doc.paragraphs] + cells)
        else:
            text = data.decode("utf-8-sig")
            if ext == "json":
                json.loads(text)
    except Exception:
        raise ValueError("The file is corrupted, encrypted or not valid UTF-8.") from None
    if not text.strip():
        raise ValueError("No readable text found (scanned PDFs need OCR).")
    if len(text) > config.MAX_CHARS:
        raise ValueError(f"Text exceeds {config.MAX_CHARS:,} characters. Split the file.")
    return text
