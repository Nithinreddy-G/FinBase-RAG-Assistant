import re
from typing import List, Dict


def clean_text(text: str) -> str:
    # The PDFs render the rupee symbol as a square glyph or as a capital I glued to the amount
    text = re.sub(r"[\u25a0\u25a9]|(?<![A-Za-z0-9])I(?=\d[\d,]*\b)", "\u20b9", text)
    text = re.sub(r"-\s*\n\s*", "", text)  # fix hyphenation across lines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    return text.strip()


def is_useful_page(text: str, min_chars: int = 50) -> bool:
    return len(text.strip()) >= min_chars


def extract_section_heading(text: str) -> str:
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        # FAQ question lines like "Q12. ..." or headings like "Section 3: ..."
        if re.match(r"^(Q\.?\s*\d+|Section\s*\d+|\d+\.\d+|[A-Z][A-Za-z ]{5,80}:)", line):
            return line[:120]
        if len(line) > 120 or line.endswith("."):
            continue
        if len(line) >= 10:
            return line[:120]
    return "General"


def extract_policy_reference(text: str) -> str:
    match = re.search(r"\b((?:SEC|FB)-POL-[A-Z0-9-]+)\b", text)
    return match.group(1) if match else ""
