import logging
from typing import Dict, List

from .embeddings import encode_single

logger = logging.getLogger("finbase.retriever")


def retrieve(
    query: str,
    store,
    top_k: int = 4,
    relevance_threshold: float = 0.45,
    min_relevance_threshold: float = 0.32,
) -> List[Dict]:
    query_embedding = encode_single(query)
    hits = store.query(query_embedding, top_k=max(top_k * 3, top_k))
    scored = []
    for hit in hits:
        similarity = 1.0 - float(hit["distance"])
        scored.append((similarity, hit))

    logger.info(
        "retrieval query=%r candidates=%s scores=%s threshold=%.3f",
        query,
        len(scored),
        [round(score, 3) for score, _ in scored],
        relevance_threshold,
    )

    results: List[Dict] = []
    seen = set()
    for similarity, hit in scored:
        if similarity < relevance_threshold or hit["chunk_id"] in seen:
            continue
        hit["similarity"] = similarity
        seen.add(hit["chunk_id"])
        results.append(hit)
        if len(results) >= top_k:
            return results

    # Keep a meaningful relevance guard, but avoid an all-or-nothing cutoff
    # when MiniLM scores a valid paraphrase slightly below the primary cutoff.
    if not results and scored:
        best_similarity, best_hit = scored[0]
        if best_similarity >= min_relevance_threshold:
            best_hit["similarity"] = best_similarity
            logger.info("using calibrated fallback result with similarity=%.3f", best_similarity)
            return [best_hit]
    return results


def has_sufficient_context(results: List[Dict]) -> bool:
    return bool(results)
