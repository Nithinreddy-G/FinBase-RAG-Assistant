# Project memory

## Product intent & audience

- **FinBase** — an assignment-style full-stack RAG chat app: users upload financial PDFs and ask questions; answers are grounded in the documents with citations.
- Core pipeline: PDF ingestion (page tracking, table extraction, rupee-symbol handling), FAQ-aware chunking, MiniLM embeddings, ChromaDB storage, Gemini answers with citations and abstention when unsupported.
- Includes 6 API endpoints, a 25-question evaluation suite with metrics script, and a 12-area pytest suite.
- Audience: assignment grader/evaluator running the stack locally; needs README with deployment instructions.

## Brand personality & voice

- Premium, polished chat experience — not a bare demo; technical docs should be thorough (README with all required sections, architecture, and evaluation docs).

## Visual design & UX direction

- Chat UI (React + Tailwind, lucide-react icons) with source citation cards and a document status panel.
- Online/offline status indicator dot in the chat header reflecting backend connectivity.

## Decisions, constraints & rationale

- Stack: Vite + React frontend; Python FastAPI backend (assignment requirement).
- **Key constraint:** the Bolt preview can only run the frontend — the Python backend cannot execute in the browser, so the status dot shows offline and questions go unanswered in preview. This is expected, not a bug; verify end-to-end by running the backend locally.
- Gemini API key is expected in `backend/.env` (never store the key value in memory or code).
- Deployment is user-managed (their own hosting); README documents hosting both frontend and backend.
- Follow `.bolt/prompt` for global build/design rules (JSX + Tailwind, lucide-react icons only, `@/` path alias, production-quality output).

## Open questions & assumptions

- Assumes user has a Gemini API key and can install Python requirements locally.
- Exact hosting choices (frontend/backend providers) left to the user per README instructions.