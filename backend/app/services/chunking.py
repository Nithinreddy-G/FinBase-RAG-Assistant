import re
from typing import Dict, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .preprocessing import extract_policy_reference, extract_section_heading


def _split_paragraphs(text: str) -> List[str]:
    return [paragraph for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()]


def _is_faq_pair(block: str) -> bool:
    return bool(re.match(r"^\s*Q\.?\s*\d+", block, flags=re.IGNORECASE)) and "?" in block


def chunk_pages(pages: List[Dict], chunk_size: int = 700, chunk_overlap: int = 100) -> List[Dict]:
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

        page_chunk_index = 0
        for unit in units:
            for piece in splitter.split_text(unit) or [unit]:
                piece = piece.strip()
                if len(piece) < 40:
                    continue
                chunks.append(
                    {
                        "chunk_id": f"{document_name}_p{page_number}_c{page_chunk_index}",
                        "text": piece,
                        "document_name": document_name,
                        "page_number": page_number,
                        "category": page.get("category", ""),
                        "section_heading": extract_section_heading(piece),
                        "policy_reference": extract_policy_reference(piece),
                    }
                )
                page_chunk_index += 1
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
