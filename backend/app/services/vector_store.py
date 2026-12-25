from typing import List, Dict, Optional
import chromadb

COLLECTION_NAME = "finbase_knowledge_base"


class VectorStore:
    def __init__(self, persist_path: str):
        self.client = chromadb.PersistentClient(path=persist_path)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: List[Dict], embeddings: List[List[float]]) -> int:
        if not chunks:
            return 0
        existing = set(self.collection.get()["ids"])
        added = 0
        for chunk, embedding in zip(chunks, embeddings):
            chunk_id = chunk["chunk_id"]
            if chunk_id in existing:
                continue  # duplicate-indexing protection
            self.collection.add(
                ids=[chunk_id],
                embeddings=[embedding],
                documents=[chunk["text"]],
                metadatas=[
                    {
                        "document_name": chunk["document_name"],
                        "page_number": chunk["page_number"],
                        "category": chunk["category"],
                        "section_heading": chunk["section_heading"],
                        "policy_reference": chunk["policy_reference"],
                    }
                ],
            )
            existing.add(chunk_id)
            added += 1
        return added

    def query(self, query_embedding: List[float], top_k: int = 4) -> List[Dict]:
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count() or 1),
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        if not result["ids"] or not result["ids"][0]:
            return hits
        for chunk_id, doc, meta, dist in zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        ):
            meta = dict(meta)
            meta["chunk_id"] = chunk_id
            meta["distance"] = dist
            meta["text"] = doc
            hits.append(meta)
        return hits

    def is_document_indexed(self, document_name: str) -> bool:
        result = self.collection.get(where={"document_name": document_name})
        return len(result["ids"]) > 0

    def delete_document_chunks(self, document_name: str) -> None:
        self.collection.delete(where={"document_name": document_name})

    def get_all_documents(self) -> Dict[str, int]:
        result = self.collection.get(include=["metadatas"])
        counts: Dict[str, int] = {}
        for meta in result["metadatas"]:
            name = meta.get("document_name", "unknown")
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
