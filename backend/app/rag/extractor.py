"""Document extraction and normalization for PDF, DOCX, and TXT municipal records."""
from dataclasses import dataclass
import hashlib
import os
import re
from typing import List, Optional


class DocumentExtractionError(ValueError):
    """Raised when a document cannot be parsed or contains no extractable text."""


@dataclass(frozen=True)
class ExtractedPage:
    """Normalized text extracted from a single document page or logical section."""

    page_number: Optional[int]
    section_title: Optional[str]
    text: str


@dataclass(frozen=True)
class ExtractedDocument:
    """Full extraction result with page-level segments and integrity hash."""

    filename: str
    file_hash: str
    page_count: int
    pages: List[ExtractedPage]


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def compute_file_hash(content: bytes) -> str:
    """Compute SHA-256 hex digest for deduplication and version tracking."""
    return hashlib.sha256(content).hexdigest()


def clean_extracted_text(raw_text: str) -> str:
    """Remove extraction artifacts and excessive whitespace while preserving paragraphs."""
    if not raw_text:
        return ""
    # Normalize line endings and strip null/control characters (keep newline and tab)
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Collapse repeated spaces/tabs on a line
    text = re.sub(r"[ \t]+", " ", text)
    # Trim trailing spaces per line
    text = "\n".join(line.strip() for line in text.split("\n"))
    # Collapse 3+ consecutive newlines to paragraph break
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _detect_heading(text_block: str) -> Optional[str]:
    """Detect a concise leading heading from the first line if it looks like a section header."""
    for line in text_block.split("\n"):
        candidate = line.strip()
        if not candidate:
            continue
        if len(candidate) <= 100 and (
            candidate.isupper()
            or re.match(r"^(section|chapter|clause|article|\d+(\.\d+)*[.)])\s+", candidate, re.IGNORECASE)
            or candidate.endswith(":")
        ):
            return candidate.rstrip(":")
        break
    return None


def _extract_pdf(content: bytes) -> List[ExtractedPage]:
    from io import BytesIO

    pages: List[ExtractedPage] = []
    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(content))
        for idx, page in enumerate(reader.pages, start=1):
            cleaned = clean_extracted_text(page.extract_text() or "")
            if cleaned:
                pages.append(
                    ExtractedPage(
                        page_number=idx,
                        section_title=_detect_heading(cleaned),
                        text=cleaned,
                    )
                )
        return pages
    except ImportError:
        pass
    except Exception as exc:
        raise DocumentExtractionError(f"Corrupt or unreadable PDF document: {exc}") from exc

    try:
        import fitz  # PyMuPDF fallback if pypdf is not installed
    except ImportError as exc:
        raise DocumentExtractionError("pypdf or PyMuPDF is required for PDF extraction.") from exc

    try:
        with fitz.open(stream=content, filetype="pdf") as doc:
            for idx, page in enumerate(doc, start=1):
                cleaned = clean_extracted_text(page.get_text("text") or "")
                if cleaned:
                    pages.append(
                        ExtractedPage(
                            page_number=idx,
                            section_title=_detect_heading(cleaned),
                            text=cleaned,
                        )
                    )
    except DocumentExtractionError:
        raise
    except Exception as exc:
        raise DocumentExtractionError(f"Corrupt or unreadable PDF document: {exc}") from exc
    return pages


def _extract_docx(content: bytes) -> List[ExtractedPage]:
    try:
        from io import BytesIO
        import docx
    except ImportError as exc:
        raise DocumentExtractionError("python-docx is required for DOCX extraction.") from exc

    pages: List[ExtractedPage] = []
    try:
        document = docx.Document(BytesIO(content))
        current_section: Optional[str] = None
        buffer: List[str] = []

        for para in document.paragraphs:
            text = clean_extracted_text(para.text)
            if not text:
                continue
            style_name = (para.style.name or "").lower() if para.style else ""
            if "heading" in style_name:
                if buffer:
                    pages.append(
                        ExtractedPage(
                            page_number=len(pages) + 1,
                            section_title=current_section,
                            text="\n\n".join(buffer),
                        )
                    )
                    buffer = []
                current_section = text[:200]
            buffer.append(text)

        for table in document.tables:
            rows = []
            for row in table.rows:
                cells = [clean_extracted_text(c.text) for c in row.cells]
                if any(cells):
                    rows.append(" | ".join(cells))
            if rows:
                buffer.append("\n".join(rows))

        if buffer:
            pages.append(
                ExtractedPage(
                    page_number=len(pages) + 1,
                    section_title=current_section or _detect_heading("\n".join(buffer)),
                    text="\n\n".join(buffer),
                )
            )
    except DocumentExtractionError:
        raise
    except Exception as exc:
        raise DocumentExtractionError(f"Corrupt or unreadable DOCX document: {exc}") from exc
    return pages


def _extract_txt(content: bytes) -> List[ExtractedPage]:
    decoded = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            decoded = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if decoded is None:
        raise DocumentExtractionError("Unable to decode TXT document using UTF-8 or Latin-1.")

    cleaned = clean_extracted_text(decoded)
    if not cleaned:
        return []
    return [
        ExtractedPage(
            page_number=1,
            section_title=_detect_heading(cleaned),
            text=cleaned,
        )
    ]


def extract_document(filename: str, content: bytes) -> ExtractedDocument:
    """Extract normalized text pages from PDF, DOCX, or TXT bytes."""
    if not content:
        raise DocumentExtractionError("Uploaded file is empty.")

    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentExtractionError(
            f"Unsupported file format '{ext or 'unknown'}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )

    if ext == ".pdf":
        pages = _extract_pdf(content)
    elif ext == ".docx":
        pages = _extract_docx(content)
    else:
        pages = _extract_txt(content)

    if not pages or not any(p.text.strip() for p in pages):
        raise DocumentExtractionError("Document contains no extractable text (empty or scanned image-only).")

    return ExtractedDocument(
        filename=os.path.basename(filename),
        file_hash=compute_file_hash(content),
        page_count=len(pages),
        pages=pages,
    )
