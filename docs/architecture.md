# FinBase – Architecture

## System Overview

```
┌─────────────────────┐         ┌──────────────────────────────────────┐
│  React + Vite + TS  │  HTTP   │           FastAPI Backend            │
│  Tailwind + Lucide  │ ──────► │  ┌────────────────────────────────┐  │
│                     │  JSON   │  │  Routes: /api/chat, /api/docs  │  │
│  - Chat UI          │         │  ├────────────────────────────────┤  │
│  - Source cards     │         │  │  Retriever (semantic search)   │  │
│  - Status panel     │         │  │  Conversation memory (in-mem)  │  │
└─────────────────────┘         │  │  LLM service (Gemini, modular) │  │
                                │  └────────────────────────────────┘
                                │         │
                                │  ┌──────▼─────────────────────────┐
                                │  │ ChromaDB (persistent, on disk) │
                                │  │ all-MiniLM-L6-v2 vectors       │
                                │  └────────────────────────────────┘
                                └──────────────────────────────────────┘
```

## RAG Pipeline (Ingestion)

1. **Load** – PyMuPDF (`fitz`) extracts text page by page; tables are extracted with `page.find_tables()` and appended as pipe-separated rows. Filenames containing `" copy"` are skipped (duplicate uploads).
2. **Preprocess** – collapse whitespace, repair hyphenation across line breaks, convert the PDF artifact character `■` to `₹`, drop near-empty pages.
3. **Chunk** – `RecursiveCharacterTextSplitter` (LangChain) with configurable `CHUNK_SIZE` / `CHUNK_OVERLAP`. FAQ question/answer pairs are kept as single units; financial condition paragraphs are not split mid-clause.
4. **Embed** – `all-MiniLM-L6-v2` (384 dimensions), run at ingestion time only.
5. **Store** – ChromaDB `PersistentClient` with cosine distance, collection `finbase_knowledge_base`. Duplicate chunk IDs are skipped (duplicate-indexing protection); already-indexed documents are skipped unless `?force=true`.

### Chunk metadata

Every chunk carries: `document_name`, `page_number`, `category`, `section_heading`, `policy_reference` (when a `SEC-POL-…` / `FB-POL-…` code appears), `chunk_id`.

## Retrieval

- The query is embedded with the same model.
- `top_k × 3` nearest chunks are fetched, then filtered by `similarity = 1 − cosine_distance ≥ RELEVANCE_THRESHOLD`, deduplicated, and truncated to `top_k`.
- If no candidate reaches the primary cutoff, the best candidate is accepted only if it reaches `MIN_RELEVANCE_THRESHOLD`; otherwise the assistant abstains (grounded = false). This preserves a relevance guard without turning valid paraphrases into false abstentions.
- Retrieval logs record the original/reformulated query, candidate scores, and thresholds for diagnosis.

## Generation

The retrieved chunks are formatted into the fixed system prompt (10 numbered instructions, including the prompt-injection defense in rule 8: retrieved content is treated as data, not instructions). When the context is insufficient the exact abstention message is returned without calling the LLM.

## Conversation memory

In-memory store keyed by conversation ID (UUID generated client-side on first message). The last 6 messages are used to reformulate follow-up questions into standalone queries ("And for seniors?" → "What is the FD interest rate for senior citizens?"). Retrieval is fresh for every turn.

## Category mapping

| File | Category |
|---|---|
| sample_1.pdf | fixed_deposits_wealth |
| sample_2.pdf | payments_upi |
| sample_3.pdf | credit_cards |
| sample_4.pdf | savings_banking |
| sample_5.pdf | personal_loans |
| sample_6.pdf | kyc_security |
| ARTH assignment PDF | assignment_reference |
