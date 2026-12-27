"""
Step 2 of the RAG pipeline: clean extracted PDF text while preserving
headings, financial figures and source references.
"""
from __future__ import annotations

import re

from app.services.document_loader import PageRecord

# Matches common PDF-extraction artifacts: repeated page headers/footers that
# appear near-identically on many pages (heuristically detected separately),
# plus page-number-only lines like "Page 12" or a lone integer on its own line.
_PAGE_NUMBER_LINE = re.compile(r"^\s*(page\s+)?\d{1,4}\s*$", re.IGNORECASE)

# Section heading patterns such as "Section 4: ..." or "4.1 Annual Percentage Rate"
_HEADING_PATTERN = re.compile(
    r"^\s*(Section\s+\d+[:.]|(\d+\.)+\d*\s+\S|FAQ\b|Q\d+[:.])", re.IGNORECASE
)

# Characters that sometimes mis-render as the rupee symbol in PDF extraction.
# The replacement character (U+FFFD) covers the generic "tofu box" case.
_MOJIBAKE_RUPEE_GENERIC = re.compile(r"[\ufffd]")
# In the supplied FinBase PDFs specifically, the rupee glyph (₹) extracts as a
# bare capital "I" immediately before a digit (e.g. "I1,000" -> "₹1,000").
# Only replace in that exact position so ordinary words starting with "I"
# (e.g. "Issuing", "Interest") are never touched.
_MOJIBAKE_RUPEE_AS_I = re.compile(r"(?<![A-Za-z0-9])I(?=\d)")


def _fix_whitespace(text: str) -> str:
    """Collapse runs of spaces/tabs into one space, without touching newlines."""
    text = re.sub(r"[ \t]+", " ", text)
    return text


def _join_broken_lines(text: str) -> str:
    """
    Join lines that were broken mid-sentence by PDF layout, while keeping
    blank lines (paragraph/section breaks) intact.

    Heuristic: if a line does not end with sentence-ending punctuation and
    the next line starts with a lowercase letter, join them with a space.
    """
    lines = text.split("\n")
    joined: list[str] = []
    buffer = ""

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            if buffer:
                joined.append(buffer)
                buffer = ""
            joined.append("")  # preserve paragraph break
            continue

        if _HEADING_PATTERN.match(line):
            if buffer:
                joined.append(buffer)
                buffer = ""
            joined.append(line)
            continue

        if not buffer:
            buffer = line
        elif buffer.endswith((".", ":", ";", "?", "!")) or line[:1].isupper():
            joined.append(buffer)
            buffer = line
        else:
            buffer = buffer + " " + line

    if buffer:
        joined.append(buffer)

    return "\n".join(joined)


def _strip_page_number_lines(text: str) -> str:
    lines = [ln for ln in text.split("\n") if not _PAGE_NUMBER_LINE.match(ln)]
    return "\n".join(lines)


def _fix_rupee_symbol(text: str) -> str:
    """
    Normalize rupee-symbol extraction artifacts without ever altering the
    numeric value itself:
    - generic replacement character (U+FFFD) -> ₹
    - bare "I" directly before a digit (as produced by these specific
      FinBase PDFs, e.g. "I1,000") -> ₹1,000
    """
    text = _MOJIBAKE_RUPEE_GENERIC.sub("₹", text)
    text = _MOJIBAKE_RUPEE_AS_I.sub("₹", text)
    return text


def clean_text(raw_text: str) -> str:
    """
    Clean a single page/chunk of extracted PDF text.

    Preserves: headings, numbers, percentages, currency symbols, tenure
    conditions (e.g. "T+2 business days"). Removes: stray page-number
    lines and redundant whitespace/broken line wraps.
    """
    text = _fix_rupee_symbol(raw_text)
    text = _strip_page_number_lines(text)
    text = _join_broken_lines(text)
    text = _fix_whitespace(text)
    # Collapse 3+ blank lines down to a single blank line
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_records(records: list[PageRecord]) -> list[PageRecord]:
    """Clean every record's text, keeping its metadata untouched."""
    cleaned: list[PageRecord] = []
    for record in records:
        cleaned_text = clean_text(record.text)
        if not cleaned_text:
            continue
        cleaned.append(PageRecord(text=cleaned_text, metadata=record.metadata))
    return cleaned


if __name__ == "__main__":
    from app.services.document_loader import load_all_pdfs

    raw = load_all_pdfs()
    cleaned = clean_records(raw)
    print(f"Cleaned {len(cleaned)} / {len(raw)} pages")
    if cleaned:
        print("--- Sample cleaned text ---")
        print(cleaned[0].text[:500])
