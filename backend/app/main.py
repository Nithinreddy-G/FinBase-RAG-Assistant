import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routes import chat, documents
from .schemas.chat_schema import HealthResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("finbase")
APP_VERSION = "1.1.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.gemini_api_key:
        logger.info("Gemini API key configured (model: %s)", settings.llm_model)
    else:
        logger.warning("GEMINI_API_KEY not set - the assistant will abstain on all questions")
    try:
        from .services.vector_store import get_vector_store

        store = get_vector_store(settings.chroma_db_path)
        if store.collection.count() == 0 or store.needs_reindex:
            from .routes.documents import run_ingestion

            result = run_ingestion()
            logger.info("startup ingestion: %s", result.message)
        else:
            logger.info("vector store ready with %d chunks", store.collection.count())
    except Exception as exc:
        logger.exception("startup ingestion failed: %s", exc)
    yield


app = FastAPI(title="FinBase Customer Support API", version=APP_VERSION, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/")
def root():
    return {"name": "FinBase Customer Support API", "version": APP_VERSION, "docs": "/docs", "health": "/health"}


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    vector_store_ready = False
    try:
        from .services.vector_store import get_vector_store

        vector_store_ready = get_vector_store(settings.chroma_db_path).collection.count() > 0
    except Exception:
        logger.exception("health check could not inspect vector store")
    return HealthResponse(
        status="ok",
        version=APP_VERSION,
        llm_configured=bool(settings.gemini_api_key),
        vector_store_ready=vector_store_ready,
    )
