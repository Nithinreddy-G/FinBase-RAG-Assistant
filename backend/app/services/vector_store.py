"""
Step 5 of the RAG pipeline: persist chunk embeddings + metadata in ChromaDB,
and avoid re-indexing from scratch every time the application starts.
"""
from __future__ import annotations

import hashlib
import os
from functools import lru_cache

import chromadb

from app.config import settings
from app.services.chunking import Chunk, chunk_records
from app.services.document_loader import load_all_pdfs
from app.services.embeddings import embed_texts
from app.services.preprocessing import clean_records


def _chunk_id(chunk: Chunk, index: int) -> str:
    """Deterministic ID so re-indexing the same content doesn't duplicate it."""
    key = f"{chunk.metadata.get('source')}|{chunk.metadata.get('page')}|{index}|{chunk.text[:50]}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


def _source_fingerprint(data_dir: str) -> str:
    """
    Hash the six PDFs' sizes + mtimes so we can detect whether the source
    documents changed since the last indexing run, instead of blindly
    re-indexing (or blindly skipping) every time the app starts.
    """
    hasher = hashlib.sha256()
    if not os.path.isdir(data_dir):
        return "no-data-dir"
    for filename in sorted(os.listdir(data_dir)):
        if not filename.lower().endswith(".pdf"):
            continue
        path = os.path.join(data_dir, filename)
        stat = os.stat(path)
        hasher.update(f"{filename}:{stat.st_size}:{int(stat.st_mtime)}".encode())
    return hasher.hexdigest()


@lru_cache(maxsize=1)
def get_chroma_client() -> chromadb.PersistentClient:
    os.makedirs(settings.vector_db_path, exist_ok=True)
    return chromadb.PersistentClient(path=settings.vector_db_path)


def get_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=settings.vector_db_collection,
        metadata={"hnsw:space": "cosine"},
    )


def is_indexed(expected_fingerprint: str | None = None) -> bool:
    """Check whether the collection already has data and (optionally) matches
    the current source document fingerprint."""
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return False
    if expected_fingerprint is None:
        return True
    try:
        stored = collection.get(ids=["__fingerprint__"], include=["metadatas"])
        stored_fp = (
            stored["metadatas"][0].get("fingerprint")
            if stored["metadatas"]
            else None
        )
        return stored_fp == expected_fingerprint
    except Exception:  # noqa: BLE001
        return False


def build_index(force: bool = False) -> int:
    """
    Load, clean, chunk, embed and store the six PDFs in ChromaDB.

    Skips re-indexing if the source PDFs haven't changed since the last
    run, unless force=True. Returns the number of chunks indexed.
    """
    fingerprint = _source_fingerprint(settings.data_dir)
    collection = get_collection()

    if not force and is_indexed(fingerprint):
        print("[vector_store] Index is up to date — skipping re-indexing.")
        return collection.count()

    if collection.count() > 0:
        print("[vector_store] Source documents changed — rebuilding index.")
        client = get_chroma_client()
        client.delete_collection(settings.vector_db_collection)
        collection = get_collection()

    raw_records = load_all_pdfs()
    cleaned_records = clean_records(raw_records)
    chunks = chunk_records(cleaned_records)

    if not chunks:
        raise RuntimeError("No chunks produced from the supplied PDFs.")

    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)
    ids = [_chunk_id(c, i) for i, c in enumerate(chunks)]
    metadatas = [c.metadata for c in chunks]

    batch_size = 100
    for start in range(0, len(ids), batch_size):
        end = start + batch_size
        collection.add(
            ids=ids[start:end],
            embeddings=embeddings[start:end],
            documents=texts[start:end],
            metadatas=metadatas[start:end],
        )

    # Record the fingerprint so future starts can skip re-indexing.
    collection.add(
        ids=["__fingerprint__"],
        embeddings=[[0.0] * len(embeddings[0])],
        documents=["__fingerprint_marker__"],
        metadatas=[{"fingerprint": fingerprint}],
    )

    print(f"[vector_store] Indexed {len(ids)} chunks from {len(cleaned_records)} pages.")
    return len(ids)


if __name__ == "__main__":
    n = build_index(force=True)
    print(f"Index built with {n} chunks.")
    print("Collection count:", get_collection().count())
