from typing import List, Dict
from .embeddings import encode_single


def retrieve(query: str, store, top_k: int = 4, relevance_threshold: float = 0.7) -> List[Dict]:
    query_embedding = encode_single(query)
    # Retrieve extra candidates so relevance filtering still leaves enough
    hits = store.query(query_embedding, top_k=top_k * 2)

    results = []
    seen = set()
    for hit in hits:
        if hit["chunk_id"] in seen:
            continue
        # cosine distance in [0, 2]; similarity = 1 - distance
        similarity = 1.0 - hit["distance"]
        if similarity < relevance_threshold:
            continue
        seen.add(hit["chunk_id"])
        results.append(hit)
        if len(results) >= top_k:
            break
    return results


def has_sufficient_context(results: List[Dict]) -> bool:
    return len(results) > 0
