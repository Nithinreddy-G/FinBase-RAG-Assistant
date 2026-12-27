"""
Step 4 of the RAG pipeline: generate embeddings for document chunks and
customer queries using the same Sentence Transformers model, loaded once
and reused (never reloaded per-request).
"""
from __future__ import annotations

from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config import settings


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load the embedding model once per process and cache it."""
    print(f"[embeddings] Loading embedding model: {settings.embedding_model}")
    return SentenceTransformer(settings.embedding_model)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of document chunks. Used during indexing."""
    model = get_embedding_model()
    vectors = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return vectors.tolist()


def embed_query(text: str) -> list[float]:
    """
    Embed a single customer query using the SAME model used for indexing.
    This consistency is essential — mixing embedding models breaks retrieval.
    """
    model = get_embedding_model()
    vector = model.encode([text], show_progress_bar=False, convert_to_numpy=True)[0]
    return vector.tolist()


if __name__ == "__main__":
    vec = embed_query("What are the personal loan foreclosure charges?")
    print("Embedding dimension:", len(vec))
