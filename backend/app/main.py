"""
FinBase Customer Support Assistant — FastAPI entrypoint.

Builds/validates the vector index on startup (skipping re-indexing when the
six source PDFs are unchanged), then serves the chat API.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routes import chat
from app.services.vector_store import build_index

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("finbase.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        build_index()
    except Exception as exc:  # noqa: BLE001
        # Don't crash the whole app if indexing fails at boot (e.g. missing
        # PDFs on a fresh deploy) — surface it clearly instead, and let
        # /health report it.
        logger.error("Failed to build/verify vector index on startup: %s", exc)
    yield


app = FastAPI(
    title="FinBase Customer Support Assistant",
    description="AI-powered FinTech customer support assistant using RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [o.strip() for o in settings.frontend_url.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)


@app.exception_handler(Exception)
def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again."},
    )


@app.get("/")
def home() -> dict:
    return {"message": "FinBase API is running"}


@app.get("/health")
def health() -> dict:
    from app.services.vector_store import get_collection

    try:
        count = get_collection().count()
        return {"status": "ok", "indexed_chunks": count}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "detail": str(exc)}
