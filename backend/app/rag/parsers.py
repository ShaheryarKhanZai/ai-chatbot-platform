"""
File-type-specific parsers that turn an uploaded file into clean plain text.

Each parser is intentionally simple and dependency-light. They all raise
`ValueError` on unreadable/corrupt input so the caller can mark the
document as FAILED with a useful error message instead of crashing a
background worker.
"""
import csv
import io

import pandas as pd
from docx import Document as DocxDocument
from pypdf import PdfReader


def parse_pdf(file_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages).strip()
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not parse PDF: {exc}") from exc


def parse_docx(file_bytes: bytes) -> str:
    try:
        doc = DocxDocument(io.BytesIO(file_bytes))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts).strip()
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not parse DOCX: {exc}") from exc


def parse_text(file_bytes: bytes) -> str:
    try:
        return file_bytes.decode("utf-8", errors="replace").strip()
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not parse text file: {exc}") from exc


def parse_csv(file_bytes: bytes) -> str:
    try:
        df = pd.read_csv(io.BytesIO(file_bytes), dtype=str, keep_default_na=False)
        lines = []
        headers = list(df.columns)
        for _, row in df.iterrows():
            row_text = "; ".join(f"{h}: {row[h]}" for h in headers if str(row[h]).strip())
            if row_text:
                lines.append(row_text)
        return "\n".join(lines).strip()
    except csv.Error as exc:
        raise ValueError(f"Could not parse CSV: {exc}") from exc


PARSERS = {
    "pdf": parse_pdf,
    "docx": parse_docx,
    "txt": parse_text,
    "md": parse_text,
    "markdown": parse_text,
    "csv": parse_csv,
}


def parse_document(file_bytes: bytes, file_extension: str) -> str:
    ext = file_extension.lower().lstrip(".")
    parser = PARSERS.get(ext)
    if parser is None:
        raise ValueError(f"Unsupported file type: .{ext}")
    text = parser(file_bytes)
    if not text:
        raise ValueError("Document parsed successfully but contains no extractable text")
    return text
