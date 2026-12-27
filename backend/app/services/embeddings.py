
"""
Generate document and customer-query embeddings using Gemini's hosted API.
Uses larger batches to reduce free-tier API request usage.
"""
import time
import math
from functools import lru_cache

from google import genai
from google.genai import types

from app.config import settings


@lru_cache(maxsize=1)
def get_embedding_client():
    """Create and cache the Gemini API client."""
    if not settings.llm_api_key:
        raise ValueError("LLM_API_KEY is not configured.")

    return genai.Client(api_key=settings.llm_api_key)


def _normalize(vector: list[float]) -> list[float]:
    """Normalize vectors for cosine similarity."""
    norm = math.sqrt(sum(value * value for value in vector))

    if norm == 0:
        raise ValueError("Gemini returned a zero embedding vector.")

    return [value / norm for value in vector]


def _embed_batch(
    texts: list[str],
    task_type: str
) -> list[list[float]]:
    """Generate embeddings for a batch of texts."""

    if not texts:
        return []

    client = get_embedding_client()

    response = client.models.embed_content(
        model=settings.embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=settings.embedding_dimensions,
        ),
    )

    if not response.embeddings:
        raise RuntimeError("Gemini returned no embeddings.")

    if len(response.embeddings) != len(texts):
        raise RuntimeError("Embedding count does not match input count.")

    vectors = [
        _normalize(list(item.values))
        for item in response.embeddings
    ]

    if any(
        len(vector) != settings.embedding_dimensions
        for vector in vectors
    ):
        raise RuntimeError("Unexpected embedding dimensions.")

    return vectors


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed document chunks using larger batches and retry handling."""

    results = []

    # Larger batches mean fewer API requests.
    batch_size = 50
    total_batches = (len(texts) + batch_size - 1) // batch_size

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        batch_number = start // batch_size + 1

        print(
            f"[embeddings] Processing batch "
            f"{batch_number} of {total_batches}"
        )

        for attempt in range(5):
            try:
                vectors = _embed_batch(
                    batch,
                    "RETRIEVAL_DOCUMENT"
                )
                results.extend(vectors)
                break

            except Exception as exc:
                error_message = str(exc)
                is_rate_limit = (
                    "429" in error_message
                    or "RESOURCE_EXHAUSTED" in error_message
                )

                if not is_rate_limit:
                    raise

                # A daily quota cannot be fixed by retrying immediately.
                if "PerDay" in error_message or "PerDay" in error_message.replace("_", ""):
                    raise RuntimeError(
                        "Gemini daily free-tier quota is exhausted. "
                        "Wait for the quota reset before trying again."
                    ) from exc

                if attempt == 4:
                    raise

                wait_seconds = 30 * (attempt + 1)

                print(
                    f"[embeddings] Temporary rate limit. "
                    f"Retrying in {wait_seconds} seconds..."
                )

                time.sleep(wait_seconds)

        # Wait between requests to reduce per-minute rate-limit errors.
        if start + batch_size < len(texts):
            time.sleep(15)

    return results


def embed_query(text: str) -> list[float]:
    """Embed a customer question for vector retrieval."""

    vectors = _embed_batch(
        [text],
        "RETRIEVAL_QUERY"
    )

    return vectors[0]


if __name__ == "__main__":
    vector = embed_query(
        "What are the personal loan foreclosure charges?"
    )

    print("Embedding dimension:", len(vector))
