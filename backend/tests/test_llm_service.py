import pytest

from app.services.llm_service import (
    ABSTENTION_MESSAGE,
    ConversationStore,
    build_sources,
    generate_answer,
    resolve_followup,
)
from app.services.retriever import RetrievedChunk


def _chunk(source="sample_5.pdf", page=21, section="Foreclosure", text="Foreclosure is 3%."):
    return RetrievedChunk(
        text=text,
        metadata={"source": source, "page": page, "category": "personal_loans", "section": section},
        distance=0.1,
    )


def test_abstains_without_retrieved_chunks():
    answer = generate_answer("Does FinBase offer a 30-year home loan?", chunks=[])
    assert answer == ABSTENTION_MESSAGE


def test_generate_answer_raises_without_api_key(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "llm_api_key", "")
    with pytest.raises(RuntimeError):
        generate_answer("What is the foreclosure charge?", chunks=[_chunk()])


def test_build_sources_deduplicates_and_uses_real_metadata():
    chunks = [_chunk(), _chunk(), _chunk(page=22, text="More foreclosure detail.")]
    sources = build_sources(chunks)
    assert len(sources) == 2  # deduped on (document, page, section)
    assert sources[0]["document"] == "sample_5.pdf"
    assert sources[0]["page"] == 21


def test_conversation_store_round_trip():
    store = ConversationStore()
    store.append("session_1", "What is the FD rate?", "7.50% p.a.")
    history = store.get_history("session_1")
    assert len(history) == 1
    assert history[0].question == "What is the FD rate?"

    store.reset("session_1")
    assert store.get_history("session_1") == []


def test_resolve_followup_uses_prior_question():
    from app.services.llm_service import ConversationTurn

    history = [ConversationTurn(question="What is the 1 year FD rate?", answer="7.50% p.a.")]
    resolved = resolve_followup("What about senior citizens?", history)
    assert "1 year FD rate" in resolved


def test_resolve_followup_leaves_standalone_question_unchanged():
    history = []
    resolved = resolve_followup("What is the minimum FD deposit?", history)
    assert resolved == "What is the minimum FD deposit?"
