import os
import fitz
from typing import List, Dict

CATEGORY_MAP = {
    "sample_1": "fixed_deposits_wealth",
    "sample_2": "payments_upi",
    "sample_3": "credit_cards",
    "sample_4": "savings_banking",
    "sample_5": "personal_loans",
    "sample_6": "kyc_security",
}


def get_category(document_name: str) -> str:
    name = document_name.lower()
    for prefix, category in CATEGORY_MAP.items():
        if name.startswith(prefix):
            return category
    return "assignment_reference"


def load_pdf(file_path: str) -> List[Dict]:
    document_name = os.path.basename(file_path)
    pages = []
    with fitz.open(file_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            text = page.get_text("text")
            # Append extracted tables (plain text extraction can mangle them)
            try:
                for table in page.find_tables():
                    for row in table.extract():
                        cells = [str(c) for c in row if c is not None]
                        if any(cells):
                            text += "\n" + " | ".join(cells)
            except Exception:
                pass
            pages.append(
                {
                    "text": text,
                    "page_number": page_number,
                    "document_name": document_name,
                    "file_path": file_path,
                }
            )
    return pages


def load_all_pdfs(data_path: str) -> List[Dict]:
    all_pages = []
    for filename in sorted(os.listdir(data_path)):
        if not filename.lower().endswith(".pdf"):
            continue
        if " copy" in filename.lower():
            continue
        all_pages.extend(load_pdf(os.path.join(data_path, filename)))
    return all_pages
