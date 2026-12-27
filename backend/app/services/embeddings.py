"""
Generate document and customer-query embeddings locally
using ChromaDB's ONNX MiniLM model.
"""

from functools import lru_cache
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from app.config import settings


@lru_cache(maxsize=1)
def get_embedding_function():
    return DefaultEmbeddingFunction()


def _embed_batch(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    results = get_embedding_function()(texts)
    vectors = [
        [float(value) for value in vector]
        for vector in results
    ]

    if len(vectors) != len(texts):
        raise RuntimeError("Embedding count mismatch.")

    if any(len(vector) != settings.embedding_dimensions for vector in vectors):
        raise RuntimeError("Unexpected embedding dimensions.")

    return vectors


def embed_texts(texts: list[str]) -> list[list[float]]:
    results = []
    batch_size = 50

    total_batches = (len(texts) + batch_size - 1) // batch_size

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        print(f"[embeddings] Processing batch {start // batch_size + 1} of {total_batches}")
        results.extend(_embed_batch(batch))

    return results


def embed_query(text: str) -> list[float]:
    return _embed_batch([text])[0]


if __name__ == "__main__":
    vector = embed_query("What are the personal loan foreclosure charges?")
    print("Embedding dimension:", len(vector))
    print("Embedding generated successfully.")
