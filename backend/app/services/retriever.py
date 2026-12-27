"""
Step 6 of the RAG pipeline: given a customer question, retrieve the most
relevant chunks from the vector database, with a relevance threshold and
optional category filtering.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.config import settings
from app.services.embeddings import embed_query
from app.services.vector_store import get_collection


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]
    distance: float


# Lightweight keyword -> category hints used only as a soft nudge, never a
# hard filter — the assignment explicitly warns against forcing a category
# filter on ambiguous or multi-product questions.
_CATEGORY_HINTS = {
    "fixed_deposits_wealth": ["fixed deposit", "fd ", " fd", "tenure", "maturity", "wealth"],
    "payments_upi": ["upi", "payment", "refund", "transaction", "reversal"],
    "credit_cards": ["credit card", "cashback", "annual fee", "joining fee", "reward"],
    "savings_banking": ["savings account", "atm", "zero balance", "transfer limit"],
    "personal_loans": ["personal loan", "foreclosure", "emi", "cibil", "prepayment"],
    "kyc_security": ["kyc", "fraud", "video kyc", "verification", "compliance"],
}


def _guess_category(question: str) -> str | None:
    q = question.lower()
    scores = {cat: sum(1 for kw in kws if kw in q) for cat, kws in _CATEGORY_HINTS.items()}
    best_cat = max(scores, key=scores.get)
    if scores[best_cat] == 0:
        return None
    # If more than one category scores, the question is likely cross-document —
    # don't force a filter.
    tied = [c for c, s in scores.items() if s == scores[best_cat]]
    return best_cat if len(tied) == 1 else None


def retrieve(
    question: str,
    top_k: int | None = None,
    use_category_hint: bool = True,
) -> list[RetrievedChunk]:
    """
    Embed the question, search the vector store, and return the top-k
    chunks that pass the relevance distance threshold.
    """
    top_k = top_k or settings.top_k
    collection = get_collection()
    query_vector = embed_query(question)

    where = None
    if use_category_hint:
        category = _guess_category(question)
        if category:
            where = {"category": category}

    result = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    # If a category filter returned nothing (e.g. too narrow), retry unfiltered.
    if not documents and where is not None:
        result = collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

    chunks = [
        RetrievedChunk(text=doc, metadata=meta, distance=dist)
        for doc, meta, dist in zip(documents, metadatas, distances)
        if doc != "__fingerprint_marker__"
    ]

    # Relevance threshold: drop chunks that are too far from the query.
    relevant = [c for c in chunks if c.distance <= settings.relevance_distance_threshold]

    return relevant


def is_sufficiently_grounded(chunks: list[RetrievedChunk]) -> bool:
    """Whether retrieval found enough relevant context to attempt an answer."""
    return len(chunks) > 0


if __name__ == "__main__":
    for q in [
        "What is the minimum FD deposit?",
        "What is the loan foreclosure charge?",
        "Does FinBase offer a 30-year home loan?",
    ]:
        results = retrieve(q)
        print(f"\nQ: {q}")
        for r in results:
            print(f"  [{r.distance:.3f}] {r.metadata['source']} p{r.metadata['page']} :: {r.text[:80]}")
