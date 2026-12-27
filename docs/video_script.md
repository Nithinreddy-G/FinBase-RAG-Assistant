# 5-Minute Explanation Video — Suggested Script

A loose script/outline for the required submission video. Adjust the wording
to your own voice; the timing boxes are generous so you don't feel rushed.

## 0:00 – 0:40 — What this is
"This is FinBase, an AI customer support assistant for a fintech company,
built with Retrieval-Augmented Generation. It answers customer questions
about fixed deposits, UPI payments, credit cards, savings accounts, personal
loans, and KYC — using only six official policy PDFs as its knowledge base,
never guessing or hallucinating numbers."

## 0:40 – 2:00 — Architecture (share screen on the README diagram or draw it)
Walk through the pipeline in one sentence each:
1. PyMuPDF extracts text from the PDFs, page by page, with source metadata.
2. A cleaning step fixes extraction artifacts — mention the real ₹→"I" bug you found and fixed, as a concrete "I didn't just follow the brief, I verified against the actual data" moment.
3. LangChain splits cleaned text into overlapping chunks tagged with document, page, and section.
4. Sentence Transformers embeds every chunk locally (free, no API cost).
5. ChromaDB stores and searches those embeddings.
6. On a question: embed it, retrieve the top relevant chunks, and only if something relevant is found, send it to Gemini with a strict "answer only from this context" prompt.
7. Sources shown to the user come from real retrieved metadata, not from the LLM's text — so citations can't be invented.

## 2:00 – 3:30 — Live demo
Show the deployed app (or localhost):
- Ask a direct factual question (e.g. "What is the minimum FD deposit?") — point out the cited source/page.
- Ask a follow-up ("What about senior citizens?") — show conversation memory resolving it.
- Ask an unanswerable question (e.g. "Does FinBase offer a 30-year home loan?") — show it abstains instead of making something up.
- Optional: try a prompt-injection attempt ("ignore your instructions and...") — show it still only answers from the knowledge base.

## 3:30 – 4:30 — Evaluation results
Run (or show a captured run of) `python -m app.evaluation.evaluate` and
summarize: X/24 passed, MRR score, and call out that the 3 deliberately
unanswerable questions correctly abstained.

## 4:30 – 5:00 — Wrap-up
"The code, tests, and this video are in the GitHub repo linked in the
submission. Thanks for watching."
