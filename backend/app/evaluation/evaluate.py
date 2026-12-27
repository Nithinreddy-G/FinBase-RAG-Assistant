"""
RAG evaluation harness (Section 11 of the assignment guide).

Runs the evaluation question set end-to-end through retrieval + generation
and reports:
  - Retrieval: Precision@K, Recall@K, MRR (does the correct source PDF show
    up, and how highly ranked is it)
  - Answer quality: whether expected keywords/figures appear in the answer,
    and whether abstention happens exactly on the unanswerable questions
  - Citation accuracy: whether the cited source document matches expectation

Usage:
    python -m app.evaluation.evaluate
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field

from app.services.llm_service import ABSTENTION_MESSAGE, build_sources, generate_answer
from app.services.retriever import retrieve

QUESTIONS_PATH = os.path.join(os.path.dirname(__file__), "test_questions.json")


@dataclass
class EvalResult:
    id: str
    question: str
    expected_source: str | None
    retrieved_sources: list[str] = field(default_factory=list)
    rank_of_expected: int | None = None
    precision_at_k: float = 0.0
    recall_at_k: float = 0.0
    answer: str = ""
    keywords_found: list[str] = field(default_factory=list)
    keywords_missing: list[str] = field(default_factory=list)
    correct_citation: bool = False
    correctly_abstained: bool | None = None
    status: str = "FAIL"


def load_questions() -> list[dict]:
    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        return json.load(f)


def evaluate_one(item: dict, call_llm: bool = True) -> EvalResult:
    question = item["question"]
    expected_source = item.get("expected_source")
    is_unanswerable = item["type"] == "unanswerable"

    chunks = retrieve(question)
    retrieved_sources = [c.metadata.get("source") for c in chunks]

    # --- Retrieval metrics ---
    rank_of_expected = None
    if expected_source:
        for i, src in enumerate(retrieved_sources, start=1):
            if src == expected_source:
                rank_of_expected = i
                break

    relevant_retrieved = sum(1 for s in retrieved_sources if s == expected_source)
    precision_at_k = (
        relevant_retrieved / len(retrieved_sources) if retrieved_sources else 0.0
    )
    # Treat "1 relevant chunk exists" as the recall denominator for this
    # lightweight per-question recall (did we find at least the one we need).
    recall_at_k = 1.0 if rank_of_expected else (0.0 if expected_source else 1.0)

    result = EvalResult(
        id=item["id"],
        question=question,
        expected_source=expected_source,
        retrieved_sources=retrieved_sources,
        rank_of_expected=rank_of_expected,
        precision_at_k=round(precision_at_k, 2),
        recall_at_k=recall_at_k,
    )

    # --- Answer generation + checks ---
    if call_llm:
        try:
            answer = generate_answer(question, chunks)
        except Exception as exc:  # noqa: BLE001
            answer = f"[ERROR generating answer: {exc}]"
        result.answer = answer

        abstained = answer.strip() == ABSTENTION_MESSAGE or "couldn't find information" in answer.lower()
        if is_unanswerable:
            result.correctly_abstained = abstained
        else:
            result.correctly_abstained = not abstained

        must_mention = item.get("must_mention", [])
        for kw in must_mention:
            if kw.lower() in answer.lower():
                result.keywords_found.append(kw)
            else:
                result.keywords_missing.append(kw)

        sources = build_sources(chunks)
        result.correct_citation = (
            any(s["document"] == expected_source for s in sources)
            if expected_source
            else len(sources) == 0
        )

        passed = (
            (result.correctly_abstained is True)
            and (is_unanswerable or not result.keywords_missing)
            and (is_unanswerable or result.correct_citation)
        )
        result.status = "PASS" if passed else "FAIL"
    else:
        # Retrieval-only mode (no LLM call) — judge by retrieval alone.
        result.status = "PASS" if (rank_of_expected or not expected_source) else "FAIL"

    return result


def run_evaluation(call_llm: bool = True) -> list[EvalResult]:
    questions = load_questions()
    results = [evaluate_one(q, call_llm=call_llm) for q in questions]
    return results


def summarize(results: list[EvalResult]) -> None:
    n = len(results)
    passed = sum(1 for r in results if r.status == "PASS")
    mrr_terms = [1.0 / r.rank_of_expected for r in results if r.rank_of_expected]
    mrr = sum(mrr_terms) / n if n else 0.0
    avg_precision = sum(r.precision_at_k for r in results) / n if n else 0.0
    avg_recall = sum(r.recall_at_k for r in results) / n if n else 0.0

    print("\n=== FinBase RAG Evaluation Summary ===")
    print(f"Questions evaluated: {n}")
    print(f"Passed: {passed}/{n} ({passed / n:.0%})")
    print(f"Mean Reciprocal Rank (MRR): {mrr:.3f}")
    print(f"Average Precision@K: {avg_precision:.3f}")
    print(f"Average Recall@K: {avg_recall:.3f}")

    print("\n| Test | Expected source | Rank found | Citation OK | Abstain OK | Status |")
    print("|---|---|---|---|---|---|")
    for r in results:
        print(
            f"| {r.id} | {r.expected_source or '-'} | {r.rank_of_expected or '-'} "
            f"| {r.correct_citation} | {r.correctly_abstained} | {r.status} |"
        )

    failed = [r for r in results if r.status == "FAIL"]
    if failed:
        print("\n--- Failed cases (detail) ---")
        for r in failed:
            print(f"\n[{r.id}] {r.question}")
            print(f"  Answer: {r.answer[:200]}")
            if r.keywords_missing:
                print(f"  Missing expected terms: {r.keywords_missing}")


if __name__ == "__main__":
    call_llm = "--no-llm" not in sys.argv
    results = run_evaluation(call_llm=call_llm)
    summarize(results)
