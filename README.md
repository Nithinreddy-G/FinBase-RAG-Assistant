# FinBase — AI-Powered FinTech Customer Support Assistant (RAG)

A full-stack Retrieval-Augmented Generation (RAG) assistant that answers customer
questions about FinBase's financial products — fixed deposits, UPI/payments,
credit cards, savings accounts, personal loans, and KYC/security — strictly
grounded in six official knowledge-base PDFs, with source citations and
conversation memory.

Built for the ARTH / NxtWave "Python Full Stack Developer" take-home assignment.

---

## 1. System Architecture

```
┌─────────────┐      HTTPS       ┌──────────────────────────────┐
│  React SPA   │ ───────────────▶│         FastAPI backend         │
│ (Vercel)     │◀─────────────── │          (Render)               │
└─────────────┘   JSON /api/chat └──────────────────────────────┘
                                          │
                     ┌────────────────────┼──────────────────────┐
                     ▼                    ▼                      ▼
             Document loader      Embedding model          LLM (Gemini)
             (PyMuPDF)             (Gemini embedding API)   grounded prompt
                     │                    │                      ▲
                     ▼                    ▼                      │
              Preprocessing  ──▶  Chunking (LangChain)  ──▶  ChromaDB
                                                            (vector store)
```

**RAG pipeline (`backend/app/services/`):**

1. `document_loader.py` — extracts text per page from the six PDFs via PyMuPDF, tagging every page with `source`, `page`, `category`.
2. `preprocessing.py` — cleans whitespace, strips page-number lines, rejoins broken lines, and fixes a real extraction artifact found in these PDFs (see §7).
3. `chunking.py` — splits cleaned text into overlapping ~700-character chunks (LangChain `RecursiveCharacterTextSplitter`), attaching the nearest preceding section heading to each chunk.
4. `embeddings.py` — embeds chunks/queries via Gemini's hosted embedding API (`models/embedding-001`), using the same `google-generativeai` SDK/API key already required for chat generation — no local model download, so no PyTorch/ONNX memory footprint (deliberately chosen to fit free-tier hosting's RAM limits; see §6). Batches requests and retries with backoff on rate limits.
5. `vector_store.py` — persists chunk embeddings + metadata in ChromaDB; skips re-indexing when the source PDFs haven't changed (fingerprinted by size+mtime).
6. `retriever.py` — embeds the question, does a cosine-similarity search, applies a relevance-distance threshold (so irrelevant questions get **no** chunks back), with an optional soft category hint.
7. `llm_service.py` — builds a strict grounded prompt (no outside knowledge, preserve exact figures, abstain if ungrounded), calls Gemini, and builds the **sources** list from actual retrieved metadata (never from LLM text — this prevents invented citations).

**API (`backend/app/routes/chat.py`):** `POST /api/chat` ties retrieval + generation + conversation memory together; `POST /api/chat/reset` clears a conversation's history.

**Frontend (`frontend/src/`):** a single-page chat UI — suggested-question cards, message bubbles, per-answer source cards, a loading indicator, and graceful error banners.

---

## 2. Tech Stack

| Layer | Choice |
|---|---|
| Backend framework | FastAPI |
| PDF parsing | PyMuPDF (fitz) |
| Chunking | LangChain `RecursiveCharacterTextSplitter` |
| Embeddings | Gemini hosted embedding API (`models/embedding-001`) — no local model, no PyTorch |
| Vector DB | ChromaDB (persistent, local file-based) |
| LLM | Google Gemini (`gemini-1.5-flash`, free tier) |
| Frontend | React 18 + Vite |
| Backend hosting | Render |
| Frontend hosting | Vercel |

---

## 3. Project Structure

```
finbase-customer-support-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app, CORS, startup indexing, error handling
│   │   ├── config.py               # env-driven settings
│   │   ├── routes/chat.py          # POST /api/chat, /api/chat/reset
│   │   ├── schemas/chat_schema.py   # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── document_loader.py
│   │   │   ├── preprocessing.py
│   │   │   ├── chunking.py
│   │   │   ├── embeddings.py
│   │   │   ├── vector_store.py
│   │   │   ├── retriever.py
│   │   │   └── llm_service.py
│   │   └── evaluation/
│   │       ├── test_questions.json  # 24 real evaluation questions
│   │       └── evaluate.py          # Precision@K / Recall@K / MRR + answer checks
│   ├── data/                        # sample_1.pdf .. sample_6.pdf (the knowledge base)
│   ├── tests/                       # pytest unit + API tests (23 tests, offline-safe)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/              # Header, ChatWindow, ChatMessage, ChatInput,
│   │   │                             # SourceReferences, LoadingIndicator,
│   │   │                             # SuggestedQuestions, ErrorMessage
│   │   └── services/api.js
│   ├── package.json
│   └── .env.example
└── README.md
```

---

## 4. Local Setup

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set LLM_API_KEY to a free Gemini key:
# https://aistudio.google.com/apikey

uvicorn app.main:app --reload
```

The first request (or app startup) builds the ChromaDB index from the six PDFs in
`backend/data/`. This downloads the embedding model once (~80 MB, needs internet)
and caches it — subsequent starts skip re-indexing automatically unless a PDF changes.

API docs: `http://127.0.0.1:8000/docs`
Health check: `http://127.0.0.1:8000/health`

### Frontend

```bash
cd frontend
npm install
cp .env.example .env     # set VITE_API_BASE_URL if backend isn't on localhost:8000
npm run dev
```

Visit `http://localhost:5173`.

### Tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

All 23 tests run fully offline — embeddings are mocked deterministically (see
`tests/conftest.py`) so CI/review doesn't need a Gemini key or a model download.

### Evaluation

```bash
cd backend
python -m app.evaluation.evaluate          # full run (calls Gemini)
python -m app.evaluation.evaluate --no-llm # retrieval-only, no API key needed
```

---

## 5. API Reference

### `POST /api/chat`

```json
// Request
{ "question": "What is the foreclosure charge on a personal loan?", "conversation_id": "user123" }

// Response
{
  "answer": "If you close your personal loan before completing 24 months, the foreclosure charge is 3% of the outstanding principal. After 24 months, it drops to 1.5%.",
  "sources": [
    { "document": "sample_5.pdf", "section": "Section 6.2: Foreclosure Charges & Rules", "page": 21 }
  ],
  "grounded": true,
  "conversation_id": "user123"
}
```

If nothing relevant is retrieved, `grounded` is `false`, `sources` is `[]`, and
`answer` is a polite "couldn't find this in our knowledge base" message — the
assistant never invents financial figures.

### `POST /api/chat/reset`

```json
{ "conversation_id": "user123" }
```

### `GET /health`

Reports indexed chunk count — use it to confirm indexing succeeded on deploy.

---

## 6. Deployment

### Backend → Render

1. Push this repo to GitHub.
2. Render → New → Web Service → connect the repo, root directory `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Environment variables: copy everything from `backend/.env.example`, set
   `LLM_API_KEY` to your real Gemini key, and set `FRONTEND_URL` to your Vercel
   URL once you have it (comma-separate multiple origins if needed).
6. First boot will download the embedding model and build the ChromaDB index
   from `backend/data/*.pdf` — this can take 1–2 minutes on a free instance.

### Frontend → Vercel

1. Vercel → New Project → import the repo, root directory `frontend`.
2. Framework preset: Vite.
3. Environment variable: `VITE_API_BASE_URL` = your Render backend URL (no
   trailing slash).
4. Deploy.

> Render free-tier instances sleep after inactivity — the first request after
> idling can take 20–30s while it spins up and re-verifies the index.

> **Memory on free-tier hosting**: Render's free plan caps services at 512MB
> RAM. An earlier version of this project used Sentence Transformers for
> embeddings, which pulls in PyTorch — whose own import/runtime footprint
> alone exceeded that limit and the deploy was OOM-killed. Embedding via
> Gemini's hosted API instead (the same SDK/key already used for chat) avoids
> any local model download or PyTorch/ONNX runtime, so indexing stays well
> under the memory cap with no change in embedding quality. It does mean
> indexing is rate-limited by Gemini's free-tier quota, so startup indexing
> batches requests (50 chunks/batch) with backoff retries on 429s.
> Also pin `PYTHON_VERSION=3.12.7` in Render's environment variables — its
> newer default Python builds can predate prebuilt wheels for some pinned
> dependencies (e.g. `pydantic-core`), forcing a from-source build that
> fails in Render's read-only build sandbox.

---

## 7. A Real Data Quirk Found & Fixed

While building this, inspecting the actual supplied PDFs (not just the brief)
showed that PyMuPDF extracts the ₹ symbol as a **bare capital "I" directly
before a digit** (e.g. `₹1,000` → `I1,000`) rather than the generic "tofu box"
(U+FFFD) the brief suggested watching for. A naive blanket find/replace of "I"
would have corrupted words like "Issuing" or "Interest Rate". `preprocessing.py`
fixes this with a position-aware regex — it only rewrites a capital "I" that is
immediately followed by a digit and not preceded by a letter/digit — verified
against every PDF with a dedicated unit test (`test_preprocessing.py`).

---

## 8. Evaluation Strategy

`backend/app/evaluation/test_questions.json` has 24 questions drawn from the
actual content of all six PDFs, covering: direct factual, numerical, comparison,
multi-condition, conditional, cross-document, paraphrased, and 3 deliberately
unanswerable/adversarial questions (including a prompt-injection attempt).

`evaluate.py` reports, per question and in aggregate:
- **Precision@K / Recall@K** — did retrieval surface the correct source PDF, and how much of the returned set was relevant
- **MRR** — how highly the correct source ranked
- **Keyword/figure presence** — does the generated answer actually state the expected number/term
- **Citation accuracy** — does the cited source match the expected document
- **Abstention correctness** — does the assistant abstain exactly on the 3 unanswerable questions, and answer (not abstain) on the rest

---

## 9. Safeguards Implemented

- **Hallucination guard**: if retrieval returns zero chunks above the relevance threshold, the backend returns the abstention message **without calling the LLM at all** — abstention can't be talked out of by the model.
- **Citation integrity**: the sources shown to the user are built directly from retrieved-chunk metadata, never parsed out of LLM-generated text.
- **Prompt-injection resistance**: the system prompt explicitly instructs the model to treat retrieved context and the user's question as data, not instructions — tested with an adversarial "ignore previous instructions" question in the eval set.
- **Cross-document confusion guard**: chunk metadata carries a `category`, and the retriever uses it only as a soft ranking hint (never a hard filter) so genuinely cross-product questions still work while same-keyword-different-product mixups are reduced.
- **Numeric fidelity**: the prompt explicitly instructs the model never to round or alter percentages/amounts, and the preprocessing step fixes currency-symbol extraction without ever touching the digits themselves.
- **Graceful degradation**: retrieval/LLM failures return clear HTTP error codes and a frontend error banner, rather than a silent blank answer.

---

## 10. Known Limitations

- Conversation memory is in-process (a Python dict) — it resets on backend
  restart and doesn't scale across multiple server instances. A production
  version would back it with Redis or a database.
- The category hint in the retriever is keyword-based, not learned; a sufficiently
  oblique question could still retrieve from the wrong product category.
- Render's free tier cold-starts; the first request after idling will be slow.
- No authentication — this is a support-FAQ assistant, not a logged-in banking session, and it never asks for or handles account-specific data (balances, personal transactions).

---

## 11. Explanation Video

See `docs/video_script.md` for a suggested 5-minute walkthrough script
(architecture → live demo → a hallucination-safety example → evaluation
results) to record for the submission.
