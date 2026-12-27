"""
Step 4 of the RAG pipeline: generate embeddings for document chunks and
customer queries.

Uses ChromaDB's bundled ONNX build of all-MiniLM-L6-v2 (via onnxruntime)
rather than the Sentence Transformers / PyTorch package. Same model, same
384-dim output, same retrieval quality — but PyTorch's own memory footprint
alone exceeds the 512MB RAM ceiling on free-tier hosting (Render's free
plan), so this avoids importing torch entirely. The model file itself is
downloaded once (from Chroma's model host) and cached locally.
"""
from __future__ import annotations

from functools import lru_cache

from chromadb.utils import embedding_functions

from app.config import settings


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the embedding function once per process and cache it."""
    print(f"[embeddings] Loading embedding model: {settings.embedding_model} (ONNX runtime)")
    return embedding_functions.DefaultEmbeddingFunction()


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of document chunks. Used during indexing."""
    model = get_embedding_model()
    vectors = model(texts)
    return [list(v) for v in vectors]


def embed_query(text: str) -> list[float]:
    """
    Embed a single customer query using the SAME model used for indexing.
    This consistency is essential — mixing embedding models breaks retrieval.
    """
    model = get_embedding_model()
    vectors = model([text])
    return list(vectors[0])


if __name__ == "__main__":
    vec = embed_query("What are the personal loan foreclosure charges?")
    print("Embedding dimension:", len(vec))
