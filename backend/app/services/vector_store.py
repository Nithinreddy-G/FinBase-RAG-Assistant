
"""
Step 5 of the RAG pipeline:
Generate embeddings in batches and save each batch immediately.
Supports resuming an interrupted indexing operation.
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


FINGERPRINT_ID = "__fingerprint__"
STORAGE_BATCH_SIZE = 50


def _chunk_id(chunk: Chunk, index: int) -> str:
    """Create a stable ID for each chunk."""
    key = (
        f"{chunk.metadata.get('source')}|"
        f"{chunk.metadata.get('page')}|"
        f"{index}|{chunk.text[:50]}"
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


def _source_fingerprint(data_dir: str) -> str:
    """Identify changes in source PDF files."""
    hasher = hashlib.sha256()

    if not os.path.isdir(data_dir):
        return "no-data-dir"

    for filename in sorted(os.listdir(data_dir)):
        if filename.lower().endswith(".pdf"):
            path = os.path.join(data_dir, filename)
            stat = os.stat(path)
            hasher.update(
                f"{filename}:{stat.st_size}:{stat.st_mtime_ns}".encode()
            )

    return hasher.hexdigest()


@lru_cache(maxsize=1)
def get_chroma_client() -> chromadb.PersistentClient:
    os.makedirs(settings.vector_db_path, exist_ok=True)
    return chromadb.PersistentClient(path=settings.vector_db_path)


def get_collection():
    return get_chroma_client().get_or_create_collection(
        name=settings.vector_db_collection,
        metadata={"hnsw:space": "cosine"},
        embedding_function=None,
    )


def _get_stored_fingerprint(collection) -> str | None:
    """Return the fingerprint marker if indexing was completed."""
    result = collection.get(
        ids=[FINGERPRINT_ID],
        include=["metadatas"],
    )

    if result["metadatas"]:
        return result["metadatas"][0].get("fingerprint")

    return None


def is_indexed(expected_fingerprint: str | None = None) -> bool:
    """Check whether the current source documents are already indexed."""
    collection = get_collection()

    if collection.count() == 0:
        return False

    stored = _get_stored_fingerprint(collection)

    if expected_fingerprint is None:
        return stored is not None

    return stored == expected_fingerprint


def build_index(force: bool = False) -> int:
    """
    Build the vector index in small storage batches.

    Already saved chunks are skipped when resuming an interrupted build.
    The completion marker is written only after every chunk is stored.
    """

    fingerprint = _source_fingerprint(settings.data_dir)
    collection = get_collection()

    if not force and is_indexed(fingerprint):
        print("[vector_store] Index is already up to date.")
        return collection.count() - 1

    stored_fingerprint = _get_stored_fingerprint(collection)

    # A completed index for different PDFs must be rebuilt.
    if stored_fingerprint is not None and stored_fingerprint != fingerprint:
        print("[vector_store] Source PDFs changed. Rebuilding index.")
        get_chroma_client().delete_collection(
            settings.vector_db_collection
        )
        collection = get_collection()

    raw_records = load_all_pdfs()
    cleaned_records = clean_records(raw_records)
    chunks = chunk_records(cleaned_records)

    if not chunks:
        raise RuntimeError("No chunks produced from the supplied PDFs.")

    ids = [_chunk_id(chunk, i) for i, chunk in enumerate(chunks)]

    # Get IDs already saved by an earlier interrupted run.
    existing_result = collection.get(include=[])
    existing_ids = set(existing_result["ids"])

    total_chunks = len(chunks)
    saved_count = sum(1 for chunk_id in ids if chunk_id in existing_ids)

    print(
        f"[vector_store] Found {saved_count} already saved "
        f"out of {total_chunks} chunks."
    )

    # Embed and save only chunks that are not yet stored.
    for start in range(0, total_chunks, STORAGE_BATCH_SIZE):
        batch_chunks = chunks[start:start + STORAGE_BATCH_SIZE]
        batch_ids = ids[start:start + STORAGE_BATCH_SIZE]

        new_items = [
            (chunk, chunk_id)
            for chunk, chunk_id in zip(batch_chunks, batch_ids)
            if chunk_id not in existing_ids
        ]

        if not new_items:
            continue

        new_chunks = [item[0] for item in new_items]
        new_ids = [item[1] for item in new_items]
        new_texts = [chunk.text for chunk in new_chunks]
        new_metadatas = [chunk.metadata for chunk in new_chunks]

        print(
            f"[vector_store] Embedding and saving "
            f"{len(new_ids)} chunks..."
        )

        embeddings = embed_texts(new_texts)

        # Save immediately after successful embedding generation.
        collection.add(
            ids=new_ids,
            embeddings=embeddings,
            documents=new_texts,
            metadatas=new_metadatas,
        )

        existing_ids.update(new_ids)
        saved_count += len(new_ids)

        print(
            f"[vector_store] Saved {saved_count}/{total_chunks} chunks."
        )

    if saved_count != total_chunks:
        raise RuntimeError(
            f"Index incomplete: saved {saved_count}/{total_chunks} chunks."
        )

    # Add completion marker only after all chunks are saved.
    collection.upsert(
        ids=[FINGERPRINT_ID],
        embeddings=[[0.0] * settings.embedding_dimensions],
        documents=["__fingerprint_marker__"],
        metadatas=[{"fingerprint": fingerprint}],
    )

    print(
        f"[vector_store] Successfully indexed "
        f"{total_chunks} chunks from {len(cleaned_records)} pages."
    )

    return total_chunks


if __name__ == "__main__":
    n = build_index()
    print(f"Index contains {n} document chunks.")
    print("Collection count:", get_collection().count())
