from typing import List, Optional

from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384
_model: Optional[SentenceTransformer] = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def encode_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    embeddings = get_model().encode(
        texts,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    result = [embedding.tolist() for embedding in embeddings]
    if any(len(embedding) != EMBEDDING_DIMENSION for embedding in result):
        raise RuntimeError(
            f"Embedding model returned an unexpected dimension; expected {EMBEDDING_DIMENSION}."
        )
    return result


def encode_single(text: str) -> List[float]:
    return encode_texts([text])[0]
