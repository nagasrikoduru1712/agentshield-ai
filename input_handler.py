"""Turn typed text, TXT files and PDF files into one standard dictionary.

Document content is returned as DATA (trusted=False), never as instructions.
"""
from pathlib import Path

import pymupdf as fitz  # PyMuPDF

MAX_BYTES = 10 * 1024 * 1024  # 10 MB


def _result(text="", source_type="unknown", filename=None, hidden=None, error=None):
    return {
        "status": "error" if error else "ok",
        "text": text,
        "hidden_text": hidden or [],
        "source_type": source_type,
        "filename": filename,
        "trusted": source_type == "typed_text",
        "errors": [error] if error else [],
    }


def _clean(text):
    lines = [line.strip() for line in text.replace("\x00", "").splitlines()]
    return "\n".join(lines).strip()


def _read_pdf(data):
    """Return (all text, text that a human probably cannot see)."""
    pages, hidden = [], []
    with fitz.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise ValueError("PDF is password protected.")
        for page in pdf:
            pages.append(page.get_text())
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        invisible = span["color"] == 0xFFFFFF or span["size"] < 4
                        if invisible and span["text"].strip():
                            hidden.append(span["text"].strip())
    return "\n".join(pages), hidden


def extract_text(file):
    """`file` can be:
    - a str: text typed by the user
    - a pathlib.Path: a TXT or PDF file on disk
    - an uploaded file object with .name and .read() (for example Streamlit)
    """
    if file is None:
        return _result(error="No input given.")
    if isinstance(file, str):
        text = _clean(file)
        return _result(text, "typed_text", error=None if text else "Input is empty.")

    name = Path(getattr(file, "name", "")).name
    kind = Path(name).suffix.lower().lstrip(".")
    if kind not in ("txt", "pdf"):
        return _result(filename=name, error="Unsupported file type. Use TXT or PDF.")
    try:
        if isinstance(file, Path):
            with open(file, "rb") as handle:
                data = handle.read(MAX_BYTES + 1)
        else:
            if hasattr(file, "seek"):
                file.seek(0)
            data = file.read(MAX_BYTES + 1)
        if not data:
            return _result("", kind, name, error="File is empty.")
        if len(data) > MAX_BYTES:
            return _result("", kind, name, error="File is larger than 10 MB.")
        if kind == "pdf":
            text, hidden = _read_pdf(data)
        else:
            encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
            text, hidden = data.decode(encoding), []
    except Exception as error:  # bad path, broken PDF, wrong encoding
        return _result("", kind, name, error=f"Could not read file: {error}")

    text = _clean(text)
    message = None if text else "No readable text found (a scanned PDF needs OCR)."
    return _result(text, kind, name, hidden, message)
