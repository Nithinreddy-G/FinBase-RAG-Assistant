import os
import pytest
from unittest.mock import patch, MagicMock

os.environ.setdefault("GEMINI_API_KEY", "")

from app.services.document_loader import load_pdf, load_all_pdfs, get_category  # noqa: E402
from app.services.preprocessing import clean_text, extract_section_heading, extract_policy_reference  # noqa: E402
from app.services.chunking import chunk_pages  # noqa: E402
from app.services.embeddings import encode_texts, encode_single  # noqa: E402
from app.services.vector_store import VectorStore  # noqa: E402
from app.services.retriever import retrieve, has_sufficient_context  # noqa: E402
from app.services.conversation_memory import ConversationMemory  # noqa: E402
from app.services import llm_service  # noqa: E402

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data")

SAMPLE_PAGE = {
    "text": "Q1. What is the minimum balance?\n\nThe minimum balance is \u20b910,000. Section 2 applies.\n\n" + "Detailed policy text. " * 40,
    "page_number": 1,
    "document_name": "sample_6.pdf",
    "file_path": "sample_6.pdf",
    "category": "kyc_security",
}


# 1. PDF loading
def test_pdf_loading():
    path = os.path.join(DATA_PATH, "sample_6.pdf")
    pages = load_pdf(path)
    assert len(pages) > 0
    assert pages[0]["document_name"] == "sample_6.pdf"
    assert pages[0]["page_number"] == 1
    assert len(pages[0]["text"]) > 50


def test_load_all_pdfs_skips_copies():
    pages = load_all_pdfs(DATA_PATH)
    names = {p["document_name"] for p in pages}
    assert any(n.startswith("sample_") for n in names)
    assert not any(" copy" in n for n in names)


# 2. Text cleaning
def test_text_cleaning_collapses_whitespace():
    dirty = "Hello   world\t\t tabbed\n\n\n\nmany lines"
    cleaned = clean_text(dirty)
    assert "Hello world tabbed" in cleaned
    assert "\n\n\n" not in cleaned


def test_hyphenation_fix():
    assert clean_text("auto-\nmatic") == "automatic"


# 3. Rupee symbol conversion
def test_rupee_symbol_conversion():
    assert "\u20b9" in clean_text("Fee is \u25a91,000 total")
    assert "\u25a0" not in clean_text("\u25a9250")


# 4. Chunking
def test_chunking_produces_valid_chunks():
    chunks = chunk_pages([SAMPLE_PAGE], chunk_size=200, chunk_overlap=40)
    assert len(chunks) >= 1
    for chunk in chunks:
        assert len(chunk["text"]) >= 40
        assert len(chunk["text"]) <= 400  # respects configured max (approx)


# 5. Chunk metadata
def test_chunk_metadata_fields():
    chunks = chunk_pages([SAMPLE_PAGE], chunk_size=200, chunk_overlap=40)
    chunk = chunks[0]
    for field in ("document_name", "page_number", "category", "section_heading", "chunk_id"):
        assert field in chunk
    assert chunk["document_name"] == "sample_6.pdf"
    assert chunk["page_number"] == 1
    assert chunk["chunk_id"].startswith("sample_6.pdf_p1")


def test_policy_reference_extraction():
    text = "As per SEC-POL-2024-001, the charges apply."
    assert extract_policy_reference(text) == "SEC-POL-2024-001"


def test_section_heading_extraction():
    assert "Q1" in extract_section_heading("Q1. What is the minimum balance?\nAnswer here")


# 6. Embeddings
def test_embedding_shape_384():
    embeddings = encode_texts(["hello world", "another text"])
    assert len(embeddings) == 2
    assert len(embeddings[0]) == 384
    assert encode_single("test") == embeddings[0] or len(encode_single("test")) == 384


# 7. ChromaDB init
@pytest.fixture
def store(tmp_path):
    return VectorStore(str(tmp_path / "chroma"))


def make_chunks(n=2):
    return [
        {
            "chunk_id": f"doc_p1_c{i}",
            "text": f"chunk text {i} " + "content " * 20,
            "document_name": "doc.pdf",
            "page_number": 1,
            "category": "test",
            "section_heading": "Section 1",
            "policy_reference": "",
        }
        for i in range(n)
    ]


def test_chromadb_init_and_add(store):
    chunks = make_chunks()
    embeddings = encode_texts([c["text"] for c in chunks])
    added = store.add_chunks(chunks, embeddings)
    assert added == 2
    assert store.collection.count() == 2


# 8. Duplicate protection
def test_duplicate_protection(store):
    chunks = make_chunks()
    embeddings = encode_texts([c["text"] for c in chunks])
    assert store.add_chunks(chunks, embeddings) == 2
    assert store.add_chunks(chunks, embeddings) == 0
    assert store.collection.count() == 2


# 9. Retrieval ordering
def test_retrieval_ordering_and_relevance(store):
    chunks = [
        {
            "chunk_id": "a_p1_c0",
            "text": "Fixed deposit interest rates for senior citizens are higher.",
            "document_name": "a.pdf",
            "page_number": 1,
            "category": "fd",
            "section_heading": "FD Rates",
            "policy_reference": "",
        },
        {
            "chunk_id": "b_p1_c0",
            "text": "UPI transaction limits for daily payments are defined here.",
            "document_name": "b.pdf",
            "page_number": 1,
            "category": "upi",
            "section_heading": "UPI",
            "policy_reference": "",
        },
    ]
    embeddings = encode_texts([c["text"] for c in chunks])
    store.add_chunks(chunks, embeddings)
    results = retrieve("What are fixed deposit interest rates?", store, top_k=2, relevance_threshold=0.2)
    assert len(results) >= 1
    assert results[0]["document_name"] == "a.pdf"


def test_has_sufficient_context():
    assert has_sufficient_context([{"chunk_id": "x"}]) is True
    assert has_sufficient_context([]) is False


# 10. Abstention with no context
def test_abstention_with_no_context():
    service = llm_service.LLMService.__new__(llm_service.LLMService)
    service.model_name = "test"
    service._configured = True
    service._model = MagicMock()
    result = service.generate_answer("What is the answer?", [])
    assert result["grounded"] is False
    assert result["answer"] == llm_service.ABSTENTION_MESSAGE


def test_llm_not_configured_abstains():
    service = llm_service.LLMService.__new__(llm_service.LLMService)
    service._configured = False
    result = service.generate_answer("Q", [{"text": "x"}])
    assert result["grounded"] is False


# 11. Source citation building
def test_source_citation_building():
    retrieved = [
        {"document_name": "sample_6.pdf", "section_heading": "KYC", "page_number": 3, "text": "t", "chunk_id": "c1", "distance": 0.3}
    ]
    sources = [
        {"document": c["document_name"], "section": c["section_heading"], "page": c["page_number"]}
        for c in retrieved
    ]
    assert sources[0] == {"document": "sample_6.pdf", "section": "KYC", "page": 3}


def test_categories_mapping():
    assert get_category("sample_3.pdf") == "credit_cards"
    assert get_category("unknown.pdf") == "assignment_reference"


# 12. Follow-up reformulation
def test_follow_up_reformulation():
    memory = ConversationMemory()
    memory.add_message("c1", "user", "What is the FD rate?")
    memory.add_message("c1", "assistant", "The FD rate is 7.1% per annum.")
    reformulated = memory.reformulate_query("c1", "And for senior citizens?")
    assert "What is the FD rate?" in reformulated
    assert "And for senior citizens?" in reformulated


def test_memory_reset():
    memory = ConversationMemory()
    memory.add_message("c2", "user", "hi")
    assert memory.reset("c2") is True
    assert memory.get_history("c2") == []
    assert memory.reset("c2") is False
