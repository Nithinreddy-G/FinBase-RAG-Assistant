"""Offline/online evaluation of the FinBase RAG pipeline.

Usage:
    python evaluate.py                # evaluate against http://localhost:8000
    python evaluate.py --api_base URL
"""
import argparse
import json
import os
import sys
from typing import Dict, List

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from app.services.embeddings import encode_single, get_model  # noqa: E402
from app.services.vector_store import get_vector_store  # noqa: E402
from app.config import get_settings  # noqa: E402

QUESTIONS_PATH = os.path.join(os.path.dirname(__file__), "test_questions.json")
ABSTENTION_PHRASE = "couldn't find information"


def load_questions() -> List[Dict]:
    with open(QUESTIONS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def retrieve_ranking(question: str, k: int) -> List[str]:
    """Return document names ranked by retrieval relevance for the query."""
    settings = get_settings()
    store = get_vector_store(settings.chroma_db_path)
    hits = store.query(encode_single(question), top_k=k)
    return [h["document_name"] for h in hits]


def precision_at_k(retrieved: List[str], expected: str, k: int) -> float:
    if not retrieved[:k]:
        return 0.0
    relevant = sum(1 for doc in retrieved[:k] if doc == expected)
    return relevant / min(k, len(retrieved))


def recall_at_k(retrieved: List[str], expected: str, k: int) -> float:
    if expected is None:
        return 1.0
    return 1.0 if expected in retrieved[:k] else 0.0


def reciprocal_rank(retrieved: List[str], expected: str) -> float:
    if expected is None:
        return 1.0
    for rank, doc in enumerate(retrieved, start=1):
        if doc == expected:
            return 1.0 / rank
    return 0.0


def answer_correctness(answer: str, expected_phrases: List[str]) -> float:
    if not expected_phrases:
        return 1.0
    lowered = answer.lower()
    hits = sum(1 for phrase in expected_phrases if phrase.lower() in lowered)
    return hits / len(expected_phrases)


def groundedness_accuracy(answer: str, grounded_flag: bool, is_answerable: bool) -> bool:
    abstaining = ABSTENTION_PHRASE in answer.lower() or not grounded_flag
    return abstaining != is_answerable or (is_answerable and grounded_flag and ABSTENTION_PHRASE not in answer.lower())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api_base", default=os.environ.get("BACKEND_API_URL", "http://localhost:8000"))
    args = parser.parse_args()
    api_base = args.api_base.rstrip("/")

    questions = load_questions()
    k = 4
    client = httpx.Client(timeout=120)

    precisions, recalls, rrs, correctness, grounded_correct, unsupported_ok = [], [], [], [], [], []
    per_question = []

    for q in questions:
        conversation_id = f"eval_{q['id']}"
        expected = q.get("expected_source")
        docs = retrieve_ranking(q["question"], k) if expected else []
        p = precision_at_k(docs, expected, k) if expected else 0.0
        r = recall_at_k(docs, expected, k)
        rr = reciprocal_rank(docs, expected) if expected else 1.0

        try:
            resp = client.post(
                f"{api_base}/api/chat",
                json={"question": q["question"], "conversation_id": conversation_id},
            )
            resp.raise_for_status()
            data = resp.json()
            answer = data["answer"]
            grounded = data["grounded"]
        except Exception as exc:
            answer, grounded = f"[API error: {exc}]", False

        if q["is_answerable"]:
            correctness.append(answer_correctness(answer, q["expected_answer_contains"]))
            grounded_correct.append(1.0 if grounded else 0.0)
        else:
            is_abstaining = ABSTENTION_PHRASE in answer.lower()
            unsupported_ok.append(1.0 if is_abstaining else 0.0)
            correctness.append(1.0 if is_abstaining else 0.0)

        precisions.append(p)
        recalls.append(r)
        rrs.append(rr)
        per_question.append(
            {
                "id": q["id"],
                "type": q["type"],
                "precision_at_k": round(p, 3),
                "recall_at_k": r,
                "mrr": round(rr, 3),
                "answer_correctness": round(correctness[-1], 3),
                "grounded": grounded,
                "answer_preview": answer[:160],
            }
        )

    def mean(values: List[float]) -> float:
        return round(sum(values) / len(values), 3) if values else 0.0

    results = {
        "num_questions": len(questions),
        "precision_at_4": mean(precisions),
        "recall_at_4": mean(recalls),
        "mrr": mean(rrs),
        "answer_correctness": mean(correctness),
        "groundedness_accuracy": mean(grounded_correct),
        "unsupported_handling_rate": mean(unsupported_ok),
        "per_question": per_question,
    }

    out_path = os.path.join(os.path.dirname(__file__), "evaluation_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(json.dumps({k: v for k, v in results.items() if k != "per_question"}, indent=2))
    print(f"\nFull results saved to {out_path}")


if __name__ == "__main__":
    main()
