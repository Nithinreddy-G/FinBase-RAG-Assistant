"""
Step 4 of the RAG pipeline: generate embeddings for document chunks and
customer queries using Gemini's hosted embedding API.

Uses the same `google-generativeai` SDK already required for chat generation
(llm_service.py) — no local model download, no PyTorch/ONNX memory
footprint, which matters on free-tier hosting with a 512MB RAM cap.
Batches requests and retries on rate limits since the free tier has request
and per-minute quotas.
"""
from __future__ import annotations

import time
from functools import lru_cache

import google.generativeai as genai

from app.config import settings

# Keep batches modest: large batches risk request-size limits and make a
# single rate-limit hit more costly to retry.
BATCH_SIZE = 50
MAX_RETRIES = 5
# Gentle pacing between batches to stay under the free tier's per-minute
# request quota; only applied between batches, never after the last one.
INTER_BATCH_DELAY_SECONDS = 5


@lru_cache(maxsize=1)
def _ensure_configured() -> bool:
    """Configure the Gemini SDK with the API key once per process."""
    if not settings.llm_api_key:
        raise RuntimeError(
            "LLM_API_KEY is not configured. Set it in your .env file "
            "(see .env.example)."
        )
    genai.configure(api_key=settings.llm_api_key)
    return True


def _is_rate_limit_error(exc: Exception) -> bool:
    message = str(exc)
    return "429" in message or "RESOURCE_EXHAUSTED" in message


def _is_daily_quota_error(exc: Exception) -> bool:
    message = str(exc).replace("_", "").lower()
    return "perday" in message


def _embed_batch(texts: list[str], task_type: str) -> list[list[float]]:
    """Embed one batch of texts, retrying with backoff on rate limits."""
    if not texts:
        return []

    _ensure_configured()

    for attempt in range(MAX_RETRIES):
        try:
            response = genai.embed_content(
                model=settings.embedding_model,
                content=texts,
                task_type=task_type,
            )
            vectors = response["embedding"]
            # A single-text call can return a flat vector instead of a
            # batch of one — normalize to always return list[list[float]].
            if vectors and isinstance(vectors[0], (int, float)):
                vectors = [vectors]
            return vectors
        except Exception as exc:  # noqa: BLE001
            if not _is_rate_limit_error(exc):
                raise
            if _is_daily_quota_error(exc):
                raise RuntimeError(
                    "Gemini's free-tier daily embedding quota is exhausted. "
                    "Wait for the quota reset before indexing again."
                ) from exc
            if attempt == MAX_RETRIES - 1:
                raise
            wait_seconds = 15 * (attempt + 1)
            print(
                f"[embeddings] Rate limited, retrying in {wait_seconds}s "
                f"(attempt {attempt + 1}/{MAX_RETRIES})"
            )
            time.sleep(wait_seconds)

    raise RuntimeError("Unreachable: retry loop exited without returning or raising.")


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of document chunks. Used during indexing."""
    results: list[list[float]] = []
    total_batches = (len(texts) + BATCH_SIZE - 1) // BATCH_SIZE

    for i, start in enumerate(range(0, len(texts), BATCH_SIZE), start=1):
        batch = texts[start : start + BATCH_SIZE]
        print(f"[embeddings] Embedding batch {i}/{total_batches} ({len(batch)} chunks)")
        results.extend(_embed_batch(batch, task_type="RETRIEVAL_DOCUMENT"))
        if start + BATCH_SIZE < len(texts):
            time.sleep(INTER_BATCH_DELAY_SECONDS)

    return results


def embed_query(text: str) -> list[float]:
    """
    Embed a single customer query using the SAME model used for indexing.
    This consistency is essential — mixing embedding models breaks retrieval.
    """
    vectors = _embed_batch([text], task_type="RETRIEVAL_QUERY")
    return vectors[0]


if __name__ == "__main__":
    vector = embed_query(
        "What are the personal loan foreclosure charges?"
    )

    print("Embedding dimension:", len(vector))
