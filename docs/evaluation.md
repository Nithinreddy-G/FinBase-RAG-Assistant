# FinBase – Evaluation Methodology

## Dataset

`backend/app/evaluation/test_questions.json` contains **25 questions built from the actual content of the six knowledge-base PDFs**, covering 8 question types:

| Type | What it tests |
|---|---|
| Direct factual | A single fact stated in a document |
| Numerical | Exact figures (rates, limits, amounts) preserved verbatim |
| Conditional | "If X, then what?" rules (e.g. liability depends on reporting window) |
| Comparison | Side-by-side policy questions |
| Multi-condition | Answers requiring several criteria at once |
| Paraphrased | Questions phrased differently from the document wording |
| Multi-document | Answers that need combining information across documents |
| Unsupported | Questions about topics NOT in the knowledge base (must abstain) |

Each record stores `expected_source`, `expected_section`, `expected_answer_contains` (phrases), and `is_answerable`.

## Metrics

- **Precision@K** – fraction of the top-K retrieved chunks that come from the expected document.
- **Recall@K** – whether the expected document appears in the top-K retrieved chunks.
- **MRR (Mean Reciprocal Rank)** – 1/rank of the first chunk from the expected document.
- **Answer correctness** – fraction of `expected_answer_contains` phrases present in the generated answer. For unsupported questions, correctness = did the assistant abstain?
- **Groundedness accuracy** – for answerable questions: was the `grounded` flag true; for unsupported: did the assistant return the exact abstention message instead of fabricating?
- **Unsupported handling rate** – of the unsupported questions, how many received the abstention message.

## Running

```bash
# 1. Start the backend (with GEMINI_API_KEY set in backend/.env)
uvicorn app.main:app --reload

# 2. Run evaluation (default: http://localhost:8000)
python app/evaluation/evaluate.py
python app/evaluation/evaluate.py --api_base https://your-backend.onrender.com
```

Results are printed as a metrics summary and saved to `app/evaluation/evaluation_results.json` with per-question detail.

## Honesty note

Scores in `evaluation_results.json` are produced only by actually running the evaluation against a live backend with a valid `GEMINI_API_KEY`. No fabricated scores are committed. If you run the evaluation without the backend running, it will report API errors per question rather than inventing numbers.
