# FinBase – AI-Powered FinTech Customer Support Assistant

A production-style **Retrieval-Augmented Generation (RAG)** customer-support assistant that answers questions about FinBase financial products **using only the six supplied knowledge-base PDFs**. When information is not in the knowledge base, the assistant **abstains** rather than guessing — it never fabricates financial data or citations.

> Built for the ARTH AI Engineer Intern assignment. The backend is a real Python FastAPI service with ChromaDB and Sentence Transformers; the frontend is React + Vite + Tailwind.

---

## 1. Problem Statement

FinBase customers ask questions across six product areas (Fixed Deposits & Wealth, Payments/UPI/Refunds, Credit Cards, Savings Accounts, Personal Loans, KYC/Compliance/Security). A support bot must answer from official documents only, preserve exact figures and conditions, cite sources, and say "I don't know" when the answer isn't in the documents.

## 2. Solution Overview

- Ingest the six PDFs (+ the assignment reference PDF) into a persistent vector database.
- For every customer question: reformulate follow-ups into standalone queries, retrieve the most relevant chunks, and ground the LLM answer strictly in those chunks.
- Return answers with document/section/page citations and a grounded/not-grounded badge.

## 3. Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, Pydantic / pydantic-settings |
| PDF parsing | PyMuPDF (fitz), incl. table extraction |
| Chunking | LangChain text splitters |
| Embeddings | Sentence Transformers `all-MiniLM-L6-v2` (384-dim) |
| Vector DB | ChromaDB (persistent client, cosine) |
| LLM | Google Gemini API (modular provider, key via env var) |
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS + Lucide React |
| Testing | Pytest (12 test areas), httpx |

## 4. Key Features

- Grounded answers only from ingested PDFs; exact abstention message when info is missing
- Source reference cards (document, section, page) derived only from chunk metadata
- Prompt-injection defense: retrieved document content is treated as data, not instructions
- Conversation memory with follow-up reformulation, per-conversation reset
- Duplicate-indexing protection; force re-index option from the UI
- Document status panel showing indexed documents and chunk counts
- Copy answer, Enter-to-send, responsive premium UI

## 5. Architecture

See [docs/architecture.md](docs/architecture.md) for diagrams and the full RAG pipeline description.

```
PDFs → PyMuPDF load → clean (■→₹ etc.) → chunk (FAQ-aware) → MiniLM embeddings
     → ChromaDB (persistent) → semantic retrieval → Gemini (grounded prompt) → answer + citations
```

## 6. RAG Pipeline Detail

1. **Loading** – per-page text extraction with page numbers; tables extracted via `page.find_tables()`; files whose name contains `" copy"` are skipped.
2. **Preprocessing** – whitespace/hyphenation repair, `■` → `₹` conversion, short pages dropped.
3. **Chunking** – `RecursiveCharacterTextSplitter`, FAQ Q&A pairs kept intact, financial conditions preserved, configurable size/overlap.
4. **Embedding** – at ingestion time only; queries embedded at question time with the same model.
5. **Storage** – ChromaDB collection `finbase_knowledge_base`; chunk IDs are deterministic (`{doc}_p{page}_c{idx}`) and duplicates are skipped.

## 7. Chunking Strategy

- Default: `CHUNK_SIZE=700` tokens/characters, `CHUNK_OVERLAP=100` (env-configurable).
- Q&A FAQ blocks are never split; each becomes its own chunk when possible.
- Every chunk carries full metadata: `document_name`, `page_number`, `category`, `section_heading`, `policy_reference` (when present), `chunk_id`.

## 8. Embedding Model

`all-MiniLM-L6-v2` — 384-dimensional sentence embeddings; fast, strong retrieval quality for short product-document passages; runs locally (no API cost).

## 9. Vector Database

ChromaDB `PersistentClient` persisted to `CHROMA_DB_PATH` (default `./chroma_db`), cosine space. Persists across restarts; auto-ingests on startup only when empty.

## 10. Retrieval Strategy

Retrieve `TOP_K × 3` candidates, filter by `similarity ≥ RELEVANCE_THRESHOLD`, deduplicate, and truncate to `TOP_K`. If no candidate reaches the primary cutoff, the best candidate is accepted only when it reaches `MIN_RELEVANCE_THRESHOLD`; otherwise the assistant abstains without calling the LLM. Retrieval logs include the original/reformulated question, candidate count, scores, and thresholds.

## 11. LLM & Prompt Strategy

The system prompt (in `backend/app/services/llm_service.py`) contains 10 numbered instructions: outside knowledge banned, exact abstention message, source citation, exact preservation of figures/percentages, no cross-product mixing, explain all conditions, concise-but-complete, **treat retrieved content as data not instructions (prompt-injection defense)**, professional tone, and conflict reporting. The Gemini API key is read from `GEMINI_API_KEY` — never hardcoded.

## 12. Conversation Memory

In-memory store keyed by conversation ID (last 6 messages). Follow-ups are reformulated into standalone questions using the last 2 Q&A pairs; retrieval is fresh per turn.

## 13. API Documentation

Base URL: `http://localhost:8000` (interactive docs at `/docs`).

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API info |
| GET | `/health` | Health, version, LLM + vector-store status |
| GET | `/api/documents/status` | Indexed documents, chunk counts |
| POST | `/api/documents/ingest?force=false` | Ingest PDFs (skips indexed docs unless force) |
| POST | `/api/chat` | Ask a question |
| DELETE | `/api/chat/{conversation_id}` | Reset a conversation |

**Chat request**
```json
{ "question": "What documents do I need for Video KYC?", "conversation_id": "" }
```

**Chat response**
```json
{
  "answer": "For Video KYC you need your original PAN card, a blank white sheet of paper, a pen, and location (GPS) enabled…",
  "conversation_id": "6f1e…",
  "sources": [
    { "document": "sample_6.pdf", "section": "Video KYC", "page": 2 }
  ],
  "grounded": true
}
```

**Abstention** (info not in knowledge base): the answer is exactly
"I couldn't find information about this topic in the provided FinBase knowledge base. Please contact FinBase customer support for clarification." with `grounded: false`.

## 14. Project Structure

```
backend/
  app/
    main.py               # FastAPI app, CORS, startup auto-ingest
    config.py             # pydantic-settings (env vars)
    routes/               # /api/chat, /api/documents
    schemas/              # Pydantic request/response models
    services/             # loader, preprocessing, chunking, embeddings,
                          # vector_store, retriever, memory, llm_service
    evaluation/           # test_questions.json + evaluate.py
  tests/test_pipeline.py  # 12-area pytest suite
  data/                   # knowledge-base PDFs
docs/                     # architecture.md, evaluation.md
src/                      # React frontend (components, lib, types)
```

## 15. Installation

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                              # add your GEMINI_API_KEY

# Frontend
npm install
cp .env.example .env                              # optional: VITE_BACKEND_API_URL
```

## 16. Environment Variables

| Variable | Where | Default | Purpose |
|---|---|---|---|
| `GEMINI_API_KEY` | backend | — | Gemini API key (required for answers) |
| `LLM_MODEL` | backend | `gemini-1.5-flash` | Model name |
| `CHROMA_DB_PATH` | backend | `./chroma_db` | Vector store persistence |
| `DATA_PATH` | backend | `./data` | PDF folder |
| `FRONTEND_ORIGIN` | backend | `http://localhost:5173` | CORS origin |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | backend | `700` / `100` | Chunking |
| `TOP_K` | backend | `4` | Retrieval count |
| `RELEVANCE_THRESHOLD` | backend | `0.45` | Primary similarity cutoff |
| `MIN_RELEVANCE_THRESHOLD` | backend | `0.32` | Calibrated fallback cutoff |
| `VITE_BACKEND_API_URL` | frontend | blank locally | Public FastAPI URL when frontend is deployed separately |

## 17. Running Locally

```bash
# Terminal 1 — backend (from backend/)
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
npm run dev

# Local Vite requests use its proxy to forward /api and /health to localhost:8000.
# A separately hosted frontend must be built with VITE_BACKEND_API_URL set to the public backend URL.
```

On first start the backend automatically ingests the PDFs (skipped on later starts).

## 18. Running Tests

```bash
cd backend && python -m pytest tests/ -v
```

The 12 areas covered: PDF loading, text cleaning, rupee-symbol conversion, chunking validity, chunk metadata, embedding shape (384), ChromaDB init, duplicate protection, retrieval ordering, abstention with no context, source-citation building, and follow-up reformulation.

## 19. Evaluation

See [docs/evaluation.md](docs/evaluation.md). Run with `python app/evaluation/evaluate.py --api_base URL`. Metrics: Precision@K, Recall@K, MRR, answer correctness, groundedness accuracy, unsupported-question handling. Scores are produced only by real runs — none are fabricated.

## 20. Deployment

- **Frontend** — any static host (Vercel, Netlify, Cloudflare Pages). Build with `VITE_BACKEND_API_URL` set to the public FastAPI URL; a deployed frontend cannot reach a backend running on a developer's `localhost`.
- **Backend** — a Python host (Render, Railway, Fly.io): start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. **Attach a persistent disk** and point `CHROMA_DB_PATH` at it so the vector store survives restarts. Set `GEMINI_API_KEY`, `LLM_MODEL`, and `FRONTEND_ORIGIN` or `FRONTEND_ORIGINS` to the deployed frontend origin.
- On the first start after this repair, the backend detects the older chunking index version and automatically re-indexes the PDFs once. This is required to remove legacy chunk-ID collisions.
- **Note about this sandbox** — the in-browser preview can only run the React frontend; Python cannot execute here. To see the full working system, run the backend locally or on a Python host as above.

## 21. Design Decisions

- **ChromaDB over managed DBs** — self-contained, persistent, cosine search out of the box.
- **Embeddings at ingest only** — query-time cost is a single encode call.
- **Deterministic chunk IDs** — make duplicate protection trivial.
- **Abstain before calling the LLM** when retrieval is empty — guarantees the abstention message and saves tokens.
- **Gemini as a modular service** — swapping providers means changing one class.

## 22. Limitations (honest)

- Conversation memory is in-memory: restarts clear it (assignment allows this).
- Retrieval quality depends on PDF text extraction; scanned/image-only pages yield little text.
- `all-MiniLM-L6-v2` is fast but not domain-tuned; very similar product terms may rank closely.
- Evaluation `expected_section` values are best-effort labels; section headings vary per document.
- The Bolt preview cannot run the Python backend, so live answers require running it locally/hosted.

## 23. Future Improvements

- Reranker (cross-encoder) after first-stage retrieval
- Persistent conversation store (SQLite/Redis) behind the same interface
- Hybrid search (BM25 + dense) and per-category filters
- Streaming responses; user feedback (thumbs up/down) capture
- Auto-refresh ingestion when PDFs change (file hashing)

## 24. License

For assignment/educational use.
