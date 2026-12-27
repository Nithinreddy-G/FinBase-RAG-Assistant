"""
Centralized configuration for the FinBase Customer Support Assistant backend.
Loads settings from environment variables (.env file) with sane defaults.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    # LLM
    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gemini-1.5-flash")

    # Embeddings — Gemini's hosted embedding API (no local model download,
    # so no PyTorch/ONNX memory footprint; matters on free-tier hosting's
    # 512MB RAM cap). Uses the same google-generativeai SDK/API key as chat.
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "models/embedding-001")
    embedding_dimensions: int = int(os.getenv("EMBEDDING_DIMENSIONS", "768"))

    # Vector store
    vector_db_path: str = os.getenv("VECTOR_DB_PATH", str(BASE_DIR / "vector_store"))
    vector_db_collection: str = os.getenv("VECTOR_DB_COLLECTION", "finbase_docs")

    # Chunking / retrieval tuning
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "700"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "100"))
    top_k: int = int(os.getenv("TOP_K", "4"))
    # ChromaDB's default distance metric returns smaller = more similar.
    # Chunks with distance above this threshold are treated as not relevant enough.
    relevance_distance_threshold: float = float(
        os.getenv("RELEVANCE_DISTANCE_THRESHOLD", "1.1")
    )

    # CORS
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # Data
    data_dir: str = os.getenv("DATA_DIR", str(BASE_DIR / "data"))

    # Category metadata for the six FinBase datasets
    category_map = {
        "sample_1.pdf": "fixed_deposits_wealth",
        "sample_2.pdf": "payments_upi",
        "sample_3.pdf": "credit_cards",
        "sample_4.pdf": "savings_banking",
        "sample_5.pdf": "personal_loans",
        "sample_6.pdf": "kyc_security",
    }


settings = Settings()
