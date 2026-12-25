import os
from fastapi import APIRouter, Query
from typing import List

from ..schemas.chat_schema import (
    DocumentStatusResponse,
    DocumentInfo,
    IngestResponse,
)
from ..services.document_loader import load_all_pdfs, get_category
from ..services.preprocessing import clean_text, is_useful_page
from ..services.chunking import chunk_pages
from ..services.embeddings import encode_texts
from ..services.vector_store import get_vector_store
from ..config import get_settings

router = APIRouter(prefix="/api/documents", tags=["documents"])


def run_ingestion(force: bool = False) -> IngestResponse:
    settings = get_settings()
    store = get_vector_store(settings.chroma_db_path)
    errors: List[str] = []
    processed = 0
    total_new_chunks = 0

    pages = load_all_pdfs(settings.data_path)
    by_doc = {}
    for page in pages:
        by_doc.setdefault(page["document_name"], []).append(page)

    for document_name, doc_pages in by_doc.items():
        try:
            if not force and store.is_document_indexed(document_name):
                continue  # skip already-indexed docs
            if force:
                store.delete_document_chunks(document_name)

            cleaned = []
            for page in doc_pages:
                text = clean_text(page["text"])
                if is_useful_page(text):
                    cleaned.append({**page, "text": text, "category": get_category(document_name)})

            chunks = chunk_pages(cleaned, settings.chunk_size, settings.chunk_overlap)
            embeddings = encode_texts([c["text"] for c in chunks])
            total_new_chunks += store.add_chunks(chunks, embeddings)
            processed += 1
        except Exception as exc:
            errors.append(f"{document_name}: {str(exc)}")

    return IngestResponse(
        message=f"Ingestion complete: {processed} document(s) processed, {total_new_chunks} new chunk(s).",
        documents_processed=processed,
        total_chunks=store.collection.count(),
        errors=errors,
    )


@router.get("/status", response_model=DocumentStatusResponse)
def document_status():
    settings = get_settings()
    store = get_vector_store(settings.chroma_db_path)
    stats = store.get_collection_stats()

    data_files = []
    if os.path.isdir(settings.data_path):
        data_files = [
            f
            for f in os.listdir(settings.data_path)
            if f.lower().endswith(".pdf") and " copy" not in f.lower()
        ]

    documents = []
    for name in sorted(data_files):
        indexed_chunks = stats["documents"].get(name, 0)
        documents.append(
            DocumentInfo(
                document_name=name,
                category=get_category(name),
                total_chunks=indexed_chunks,
                indexed=indexed_chunks > 0,
            )
        )

    return DocumentStatusResponse(
        total_documents=len(documents),
        total_chunks=stats["total_chunks"],
        documents=documents,
        vector_store_ready=stats["total_chunks"] > 0,
    )


@router.post("/ingest", response_model=IngestResponse)
def ingest(force: bool = Query(False)):
    return run_ingestion(force=force)
