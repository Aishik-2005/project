"""Context-preserving recursive chunking with page and metadata traceability."""
from dataclasses import dataclass
import re
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.rag.extractor import ExtractedPage


@dataclass(frozen=True)
class DocumentChunkData:
    """A single chunk ready for embedding, persistence, and retrieval."""

    chunk_index: int
    page_number: Optional[int]
    section_title: Optional[str]
    content: str
    token_count: int
    metadata: Dict[str, Any]


def estimate_tokens(text: str) -> int:
    """Deterministic lightweight token count estimator (~1.3 tokens per word)."""
    words = text.split()
    if not words:
        return 0
    return max(len(words), int(round(len(words) * 1.25)))


def _split_by_separators(text: str, max_tokens: int) -> List[str]:
    """Recursively split text along paragraph, line, sentence, and word boundaries."""
    if estimate_tokens(text) <= max_tokens:
        return [text.strip()] if text.strip() else []

    separators = ["\n\n", "\n", r"(?<=[.!?])\s+", " "]
    for sep in separators:
        parts = re.split(sep, text) if sep.startswith("(") else text.split(sep)
        parts = [p.strip() for p in parts if p and p.strip()]
        if len(parts) <= 1:
            continue

        merged: List[str] = []
        current: List[str] = []
        joiner = "\n\n" if sep == "\n\n" else ("\n" if sep == "\n" else " ")

        for part in parts:
            candidate = joiner.join(current + [part]) if current else part
            if estimate_tokens(candidate) <= max_tokens:
                current.append(part)
            else:
                if current:
                    merged.append(joiner.join(current))
                    current = []
                if estimate_tokens(part) > max_tokens:
                    # Recurse for oversized single unit
                    merged.extend(_split_by_separators(part, max_tokens))
                else:
                    current = [part]
        if current:
            merged.append(joiner.join(current))
        if merged:
            return merged

    # Hard word-slice fallback
    words = text.split()
    step = max(20, int(max_tokens * 0.8))
    return [" ".join(words[i : i + step]) for i in range(0, len(words), step)]


def _apply_overlap(segments: List[str], overlap_tokens: int) -> List[str]:
    """Prepend bounded trailing context from the previous segment without duplicating whole chunks."""
    if overlap_tokens <= 0 or len(segments) <= 1:
        return segments

    overlapped = [segments[0]]
    overlap_words = max(10, int(overlap_tokens / 1.25))
    for i in range(1, len(segments)):
        prev_words = segments[i - 1].split()
        tail = " ".join(prev_words[-overlap_words:]) if prev_words else ""
        if tail and not segments[i].startswith(tail):
            overlapped.append(f"{tail}\n{segments[i]}")
        else:
            overlapped.append(segments[i])
    return overlapped


def chunk_extracted_pages(
    pages: List[ExtractedPage],
    document_meta: Dict[str, Any],
    chunk_size_tokens: Optional[int] = None,
    chunk_overlap_tokens: Optional[int] = None,
) -> List[DocumentChunkData]:
    """Chunk extracted pages while preserving page numbers, sections, and document metadata."""
    max_tokens = chunk_size_tokens or settings.RAG_CHUNK_SIZE_TOKENS
    overlap_tokens = chunk_overlap_tokens if chunk_overlap_tokens is not None else settings.RAG_CHUNK_OVERLAP_TOKENS

    chunks: List[DocumentChunkData] = []
    idx = 0

    for page in pages:
        raw_segments = _split_by_separators(page.text, max_tokens=max_tokens)
        page_segments = _apply_overlap(raw_segments, overlap_tokens=overlap_tokens)
        for seg in page_segments:
            cleaned = seg.strip()
            if not cleaned:
                continue
            meta = {
                **document_meta,
                "page_number": page.page_number,
                "section_title": page.section_title,
            }
            chunks.append(
                DocumentChunkData(
                    chunk_index=idx,
                    page_number=page.page_number,
                    section_title=page.section_title,
                    content=cleaned,
                    token_count=estimate_tokens(cleaned),
                    metadata=meta,
                )
            )
            idx += 1

    return chunks
