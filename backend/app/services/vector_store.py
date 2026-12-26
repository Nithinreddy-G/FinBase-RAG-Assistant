import logging
from typing import Dict, List, Optional

import chromadb

from .embeddings import EMBEDDING_DIMENSION, MODEL_NAME

COLLECTION_NAME = "finbase_knowledge_base"
INDEX_VERSION = "2"
logger = logging.getLogger("finbase.vector_store")


class VectorStore:
    def __init__(self, persist_path: str):
        self.client = chromadb.PersistentClient(path=persist_path)
        collections = self.client.list_collections()
        existing_names = {
            item.name if hasattr(item, "name") else str(item)
            for item in collections
        }
        existing = self.client.get_collection(name=COLLECTION_NAME) if COLLECTION_NAME in existing_names else None
        existing_metadata = dict(existing.metadata or {}) if existing else {}
        if existing and existing_metadata.get("hnsw:space", "cosine") != "cosine":
            raise RuntimeError("ChromaDB collection must use cosine distance. Recreate the vector store before starting FinBase.")
        self.needs_reindex = existing is not None and existing_metadata.get("finbase_index_version") != INDEX_VERSION
        collection_metadata = {
            **existing_metadata,
            "hnsw:space": existing_metadata.get("hnsw:space", "cosine"),
            "finbase_index_version": INDEX_VERSION,
            "embedding_model": MODEL_NAME,
            "embedding_dimension": str(EMBEDDING_DIMENSION),
        }
        if existing is None:
            self.collection = self.client.create_collection(
                name=COLLECTION_NAME,
                metadata=collection_metadata,
            )
        else:
            self.collection = existing
            if existing_metadata != collection_metadata:
                self.collection.modify(metadata=collection_metadata)
        self._validate_existing_embeddings()

    def _validate_existing_embeddings(self) -> None:
        if self.collection.count() == 0:
            return
        sample = self.collection.get(limit=1, include=["embeddings"])
        embeddings = sample.get("embeddings")
        if embeddings is None or len(embeddings) == 0:
            return
        if len(embeddings[0]) != EMBEDDING_DIMENSION:
            raise RuntimeError(
                f"ChromaDB contains {len(embeddings[0])}-dimensional vectors, "
                f"but {MODEL_NAME} requires {EMBEDDING_DIMENSION}. Re-index the documents."
            )

    def add_chunks(self, chunks: List[Dict], embeddings: List[List[float]]) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("Each chunk must have exactly one embedding.")
        if not chunks:
            return 0
        if any(len(embedding) != EMBEDDING_DIMENSION for embedding in embeddings):
            raise ValueError(f"All embeddings must have {EMBEDDING_DIMENSION} dimensions.")

        existing = set(self.collection.get()["ids"])
        new_chunks = []
        new_embeddings = []
        seen = set()
        for chunk, embedding in zip(chunks, embeddings):
            chunk_id = chunk["chunk_id"]
            if chunk_id in existing or chunk_id in seen:
                continue
            seen.add(chunk_id)
            new_chunks.append(chunk)
            new_embeddings.append(embedding)

        if not new_chunks:
            return 0
        self.collection.add(
            ids=[chunk["chunk_id"] for chunk in new_chunks],
            embeddings=new_embeddings,
            documents=[chunk["text"] for chunk in new_chunks],
            metadatas=[
                {
                    "document_name": chunk["document_name"],
                    "page_number": chunk["page_number"],
                    "category": chunk["category"],
                    "section_heading": chunk["section_heading"],
                    "policy_reference": chunk["policy_reference"],
                    "chunk_id": chunk["chunk_id"],
                }
                for chunk in new_chunks
            ],
        )
        return len(new_chunks)

    def query(self, query_embedding: List[float], top_k: int = 4) -> List[Dict]:
        if len(query_embedding) != EMBEDDING_DIMENSION:
            raise ValueError(f"Query embedding must have {EMBEDDING_DIMENSION} dimensions.")
        count = self.collection.count()
        if count == 0:
            return []
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        hits: List[Dict] = []
        for chunk_id, doc, meta, distance in zip(
            result.get("ids", [[]])[0],
            result.get("documents", [[]])[0],
            result.get("metadatas", [[]])[0],
            result.get("distances", [[]])[0],
        ):
            item = dict(meta or {})
            item.update({"chunk_id": chunk_id, "distance": float(distance), "text": doc})
            hits.append(item)
        return hits

    def is_document_indexed(self, document_name: str) -> bool:
        return bool(self.collection.get(where={"document_name": document_name})["ids"])

    def delete_document_chunks(self, document_name: str) -> None:
        self.collection.delete(where={"document_name": document_name})

    def get_all_documents(self) -> Dict[str, int]:
        result = self.collection.get(include=["metadatas"])
        counts: Dict[str, int] = {}
        for metadata in result.get("metadatas") or []:
            name = (metadata or {}).get("document_name", "unknown")
            counts[name] = counts.get(name, 0) + 1
        return counts

    def get_collection_stats(self) -> Dict:
        return {"total_chunks": self.collection.count(), "documents": self.get_all_documents()}


_store: Optional[VectorStore] = None


def get_vector_store(persist_path: str = "./chroma_db") -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore(persist_path)
    return _store
