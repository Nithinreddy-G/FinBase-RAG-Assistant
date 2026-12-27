"""
Step 1 of the RAG pipeline: load the six FinBase PDF documents and extract
their text into structured records that carry traceable source metadata.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import pymupdf as fitz  # PyMuPDF (new import path; "fitz" alias kept for readability below)

from app.config import settings


@dataclass
class PageRecord:
    """One page of extracted text with traceable source metadata."""

    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def _category_for(filename: str) -> str:
    return settings.category_map.get(filename, "uncategorized")


def load_pdf(file_path: str) -> list[PageRecord]:
    """
    Open a single PDF with PyMuPDF and extract text page by page.

    Each page becomes a PageRecord carrying the source filename, page
    number (1-indexed) and product category, so every downstream chunk
    can always be traced back to exactly where it came from.
    """
    filename = os.path.basename(file_path)
    category = _category_for(filename)
    records: list[PageRecord] = []

    document = fitz.open(file_path)
    try:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text")
            if not text or not text.strip():
                continue
            records.append(
                PageRecord(
                    text=text,
                    metadata={
                        "source": filename,
                        "page": page_number,
                        "category": category,
                    },
                )
            )
    finally:
        document.close()

    return records


def load_all_pdfs(data_dir: str | None = None) -> list[PageRecord]:
    """
    Load every PDF found in the data directory (expected: sample_1.pdf .. sample_6.pdf).

    Returns a flat list of PageRecord objects covering all six documents.
    Missing files are skipped with a warning rather than raising, so a
    partial knowledge base can still be indexed and tested during development.
    """
    data_dir = data_dir or settings.data_dir
    all_records: list[PageRecord] = []

    if not os.path.isdir(data_dir):
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    pdf_files = sorted(f for f in os.listdir(data_dir) if f.lower().endswith(".pdf"))
    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in {data_dir}. Expected sample_1.pdf .. sample_6.pdf."
        )

    for filename in pdf_files:
        path = os.path.join(data_dir, filename)
        try:
            records = load_pdf(path)
            all_records.extend(records)
            print(f"[document_loader] Loaded {filename}: {len(records)} pages")
        except Exception as exc:  # noqa: BLE001
            print(f"[document_loader] WARNING: failed to load {filename}: {exc}")

    return all_records


if __name__ == "__main__":
    recs = load_all_pdfs()
    print(f"Total pages loaded: {len(recs)}")
    if recs:
        print("Sample record metadata:", recs[0].metadata)
        print("Sample text (first 300 chars):", recs[0].text[:300])
