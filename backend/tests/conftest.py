"""
Shared pytest fixtures.

The real embedding model (Gemini's hosted embedding API) needs network access
and a valid API key. To keep unit tests fast and runnable offline/in CI, we
patch `app.services.embeddings._embed_batch` — the single choke point both
`embed_texts` and `embed_query` call through — with a deterministic
hash-based embedding that behaves consistently (same text -> same vector)
without any network call. Integration tests that need real semantic
retrieval quality should be run manually with
`python -m app.evaluation.evaluate` once a real Gemini API key is available.
"""
import hashlib
import os
import shutil
import tempfile
import uuid

import pytest


def _fake_vector(text: str, dim: int = 32) -> list[float]:
    """Deterministic pseudo-embedding: same input text -> same vector."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    # Repeat/trim the digest bytes to the desired dimension and scale to [-1, 1]
    raw = (digest * ((dim // len(digest)) + 1))[:dim]
    return [(b - 128) / 128.0 for b in raw]


def _fake_embed_batch(texts, task_type="RETRIEVAL_DOCUMENT"):
    """
    Stand-in for `embeddings._embed_batch` that needs no network access and
    no API key. Matches its real signature/shape: list[str] -> list[vector].
    """
    if isinstance(texts, str):
        texts = [texts]
    return [_fake_vector(t) for t in texts]


@pytest.fixture(autouse=True)
def patch_embeddings(monkeypatch):
    """
    Patch at the single choke point (_embed_batch) so every module that
    already imported embed_texts/embed_query — app.services.embeddings,
    vector_store, retriever — transparently uses the fake embedder, with no
    network call, no API key required, and no per-module re-patching needed.
    """
    from app.services import embeddings

    embeddings._ensure_configured.cache_clear()
    monkeypatch.setattr(embeddings, "_ensure_configured", lambda: True)
    monkeypatch.setattr(embeddings, "_embed_batch", _fake_embed_batch)
    yield


@pytest.fixture
def isolated_vector_db(monkeypatch):
    """
    Point the vector store at a brand-new throwaway directory AND a unique
    collection name for this test only, so chromadb's in-process client
    registry (which can outlive a deleted directory) never leaks state
    between tests.
    """
    from app.config import settings
    from app.services import vector_store

    tmp_dir = tempfile.mkdtemp(prefix="finbase_test_vdb_")
    unique_collection = f"test_collection_{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(settings, "vector_db_path", tmp_dir)
    monkeypatch.setattr(settings, "vector_db_collection", unique_collection)
    vector_store.get_chroma_client.cache_clear()
    yield
    vector_store.get_chroma_client.cache_clear()
    shutil.rmtree(tmp_dir, ignore_errors=True)
