"""
Step 3 of the RAG pipeline: split cleaned documents into meaningful,
traceable chunks with metadata, using section-aware splitting so headings
stay attached to their content and FAQ Q/A pairs aren't torn apart.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from app.services.document_loader import PageRecord

_HEADING_PATTERN = re.compile(
    r"^\s*(Section\s+\d+[:.].*|(\d+\.)+\d*\s+\S.*)", re.IGNORECASE
)


@dataclass
class Chunk:
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def _headings_in(text: str) -> list[str]:
    """Return every heading-looking line within a piece of text, in order."""
    return [
        line.strip()
        for line in text.split("\n")
        if _HEADING_PATTERN.match(line.strip())
    ]


def chunk_records(
    records: list[PageRecord],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[Chunk]:
    """
    Split each cleaned page record into overlapping chunks using
    LangChain's RecursiveCharacterTextSplitter, carrying forward the
    source/page/category metadata plus a best-effort detected section
    heading for every chunk.
    """
    chunk_size = chunk_size or settings.chunk_size
    chunk_overlap = chunk_overlap or settings.chunk_overlap

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[Chunk] = []
    for record in records:
        # Track the running section heading as we walk through this page's
        # pieces in order, so each chunk gets the heading that actually
        # introduces it (its own first heading if it has one, otherwise
        # whatever heading was most recently seen) rather than the last
        # heading anywhere on the page.
        running_section: str | None = None
        pieces = splitter.split_text(record.text)
        for piece in pieces:
            if not piece.strip():
                continue
            headings = _headings_in(piece)
            metadata = dict(record.metadata)
            metadata["section"] = (headings[0] if headings else running_section) or "General"
            if headings:
                running_section = headings[-1]
            chunks.append(Chunk(text=piece.strip(), metadata=metadata))

    return chunks


if __name__ == "__main__":
    from app.services.document_loader import load_all_pdfs
    from app.services.preprocessing import clean_records

    raw = load_all_pdfs()
    cleaned = clean_records(raw)
    chunks = chunk_records(cleaned)
    print(f"Produced {len(chunks)} chunks from {len(cleaned)} pages")
    if chunks:
        print("--- Sample chunk ---")
        print(chunks[0].metadata)
        print(chunks[0].text[:300])
