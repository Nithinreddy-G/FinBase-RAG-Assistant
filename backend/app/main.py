"""
FinBase Customer Support Assistant — FastAPI entrypoint.

Starts the API immediately and builds the vector index
in a background thread.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routes import chat
from app.services.vector_store import build_index, get_collection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("finbase.main")


def index_documents(app: FastAPI):
    try:
        app.state.index_status = "indexing"
        count = build_index()
        app.state.index_status = "ready"
        logger.info("Successfully indexed %s chunks.", count)

    except Exception:
        app.state.index_status = "error"
        logger.exception("Background indexing failed.")


@asynccontextmanager
async def lifespan(app: FastAPI):

    app.state.index_status = "indexing"

    # Run indexing without blocking server startup.
    asyncio.create_task(
        asyncio.to_thread(index_documents, app)
    )

    logger.info("API starting. Document indexing runs in background.")

    yield


app = FastAPI(
    title="FinBase Customer Support Assistant",
    description="AI-powered FinTech customer support assistant using RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    o.strip()
    for o in settings.frontend_url.split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)


@app.exception_handler(Exception)
def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:

    logger.exception("Unhandled error on %s", request.url.path)

    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred. Please try again."
        },
    )


@app.get("/")
def home():
    return {"message": "FinBase API is running"}


@app.get("/health")
def health():

    try:
        count = get_collection().count()

        # Exclude the fingerprint marker.
        indexed_chunks = max(0, count - 1) if count else 0

        return {
            "status": "ok",
            "index_status": app.state.index_status,
            "indexed_chunks": indexed_chunks
        }

    except Exception as exc:

        return {
            "status": "error",
            "index_status": app.state.index_status,
            "detail": str(exc)
        }