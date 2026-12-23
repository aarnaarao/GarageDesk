"""Parser wrapper: every parser returns the same thing, a list of Page(number, text), numbered from 1 like the printed PDF viewer."""
from dataclasses import dataclass
from pathlib import Path


class ParseError(Exception):
    """The file could not be read as a PDF (corrupt, encrypted, or no text in it). The message is shown to the Owner."""


@dataclass
class Page:
    number: int
    text: str


def parse_pypdf(path: str | Path) -> list[Page]:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            # Many manuals are "encrypted" only to block copying/printing; they open with an empty password.
            try:
                opened = reader.decrypt("")
            except Exception as exc:  # e.g. AES needs the 'cryptography' package
                raise ParseError(f"The PDF is encrypted and could not be opened ({exc}). Install requirements again, or remove the encryption first.") from exc
            if not opened:
                raise ParseError("The PDF is password-protected.")
        return [Page(i, page.extract_text() or "") for i, page in enumerate(reader.pages, start=1)]
    except ParseError:
        raise
    except (PyPdfError, ValueError, KeyError, OSError, TypeError, AttributeError, RecursionError) as exc:
        raise ParseError(f"pypdf could not read this file: {exc}") from exc


def parse_pdfplumber(path: str | Path) -> list[Page]:
    import pdfplumber
    try:
        with pdfplumber.open(str(path)) as pdf:
            return [Page(i, page.extract_text() or "") for i, page in enumerate(pdf.pages, start=1)]
    except Exception as exc:  # pdfminer raises many different error types for broken files
        raise ParseError(f"pdfplumber could not read this file: {exc}") from exc


PARSERS = {"pypdf": parse_pypdf, "pdfplumber": parse_pdfplumber}


def sanitize_text(text: str) -> str:
    """Remove characters PostgreSQL/UTF-8 cannot store: NUL bytes and lone surrogates (seen in real manuals)."""
    return text.replace("\x00", "").encode("utf-8", "ignore").decode("utf-8")


def parse_pdf(path: str | Path, parser: str = "pypdf") -> list[Page]:
    if parser not in PARSERS:
        raise ParseError(f"Unknown parser '{parser}'. Use one of: {', '.join(PARSERS)}.")
    pages = PARSERS[parser](path)
    for p in pages:
        p.text = sanitize_text(p.text)
    if not pages:
        raise ParseError("The PDF has no pages.")
    if not any(p.text.strip() for p in pages):
        raise ParseError("No text could be extracted. This looks like a scanned PDF (OCR is a stretch item, not built yet).")
    return pages
