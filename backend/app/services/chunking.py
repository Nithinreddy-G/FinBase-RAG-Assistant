import re
from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .preprocessing import extract_section_heading, extract_policy_reference


def _split_paragraphs(text: str) -> List[str]:
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def _is_faq_pair(block: str) -> bool:
    return bool(re.match(r"^\s*Q\.?\s*\d+", block, flags=re.IGNORECASE)) and "?" in block


def chunk_pages(
    pages: List[Dict],
    chunk_size: int = 700,
    chunk_overlap: int = 100,
) -> List[Dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: List[Dict] = []

    for page in pages:
        text = page["text"].strip()
        if not text:
            continue
        document_name = page["document_name"]
        page_number = page["page_number"]

        blocks = _split_paragraphs(text)
        # Keep FAQ Q&A pairs intact by treating each pair as its own chunk unit
        units: List[str] = []
        buffer = ""
        for block in blocks:
            if _is_faq_pair(block) and buffer.strip():
                units.append(buffer)
                buffer = block
            else:
                buffer = (buffer + "\n\n" + block).strip()
        if buffer.strip():
            units.append(buffer)

        for unit in units:
            pieces = splitter.split_text(unit) or [unit]
            for idx, piece in enumerate(pieces):
                piece = piece.strip()
                if len(piece) < 40:
                    continue
                chunks.append(
                    {
                        "chunk_id": f"{document_name}_p{page_number}_c{idx}",
                        "text": piece,
                        "document_name": document_name,
                        "page_number": page_number,
                        "category": page.get("category", ""),
                        "section_heading": extract_section_heading(piece),
                        "policy_reference": extract_policy_reference(piece),
                    }
                )
    return chunks


def build_chunk_metadata(chunk: Dict) -> Dict:
    return {
        "document_name": chunk["document_name"],
        "page_number": chunk["page_number"],
        "category": chunk["category"],
        "section_heading": chunk["section_heading"],
        "policy_reference": chunk["policy_reference"],
        "chunk_id": chunk["chunk_id"],
    }
