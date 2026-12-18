"""Turn an uploaded resume (PDF, DOCX or TXT) into plain text."""

import io
import re
from pathlib import Path

import docx
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MIN_CHARS = 50


class UnsupportedFileError(Exception):
    pass


class UnreadableFileError(Exception):
    pass


def _from_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _from_docx(data: bytes) -> str:
    document = docx.Document(io.BytesIO(data))
    lines = [p.text for p in document.paragraphs]
    # Many resume templates put skills or contact details in tables.
    for table in document.tables:
        for row in table.rows:
            lines.append(" | ".join(cell.text for cell in row.cells if cell.text.strip()))
    return "\n".join(lines)


def _from_txt(data: bytes) -> str:
    return data.decode("utf-8", errors="ignore")


_READERS = {".pdf": _from_pdf, ".docx": _from_docx, ".txt": _from_txt}


def extract_text(filename: str, data: bytes) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileError("Upload a PDF, DOCX or TXT file.")

    try:
        text = _READERS[extension](data)
    except Exception as exc:
        raise UnreadableFileError(
            "This file could not be read. It may be corrupted or password protected."
        ) from exc

    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text).strip()
    if len(text) < MIN_CHARS:
        raise UnreadableFileError(
            "No readable text found in this file. If it is a scanned PDF, export a text-based PDF instead."
        )
    return text
