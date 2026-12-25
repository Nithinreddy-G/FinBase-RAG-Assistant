import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routes import chat, documents
from .schemas.chat_schema import HealthResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("finbase")

APP_VERSION = "1.0.0"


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
        if store.collection.count() == 0:
            logger.info("Vector store empty - running initial ingestion")
            from .routes.documents import run_ingestion

            result = run_ingestion()
            logger.info("Startup ingestion: %s", result.message)
        else:
            logger.info("Vector store already populated (%d chunks)", store.collection.count())
    except Exception as exc:
        logger.error("Startup ingestion failed: %s", exc)
    yield


app = FastAPI(
    title="FinBase Customer Support API",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/")
def root():
    return {
        "name": "FinBase Customer Support API",
        "version": APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse)
def health():
    settings = get_settings()
    vector_store_ready = False
    try:
        from .services.vector_store import get_vector_store

        vector_store_ready = get_vector_store(settings.chroma_db_path).collection.count() > 0
    except Exception:
        pass
    return HealthResponse(
        status="ok",
        version=APP_VERSION,
        llm_configured=bool(settings.gemini_api_key),
        vector_store_ready=vector_store_ready,
    )
