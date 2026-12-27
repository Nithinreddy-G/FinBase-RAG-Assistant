"""
Centralized configuration for the FinBase Customer Support Assistant backend.
Loads settings from environment variables (.env file) with sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:

    # ==========================================
    # LLM CONFIGURATION
    # ==========================================

    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv(
        "LLM_MODEL",
        "gemini-3.5-flash-lite"
    )

    # ==========================================
    # EMBEDDING CONFIGURATION
    # ==========================================

    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL",
        "all-MiniLM-L6-v2"
    )

    embedding_dimensions: int = int(
        os.getenv("EMBEDDING_DIMENSIONS", "384")
    )

    # ==========================================
    # VECTOR DATABASE CONFIGURATION
    # ==========================================

    vector_db_path: str = os.getenv(
        "VECTOR_DB_PATH",
        str(BASE_DIR / "vector_store")
    )

    vector_db_collection: str = os.getenv(
        "VECTOR_DB_COLLECTION",
        "finbase_docs_minilm_384"
    )

    # ==========================================
    # DOCUMENT CHUNKING CONFIGURATION
    # ==========================================

    chunk_size: int = int(
        os.getenv("CHUNK_SIZE", "700")
    )

    chunk_overlap: int = int(
        os.getenv("CHUNK_OVERLAP", "100")
    )

    # ==========================================
    # RETRIEVAL CONFIGURATION
    # ==========================================

    top_k: int = int(
        os.getenv("TOP_K", "4")
    )

    # ChromaDB returns smaller distances for more similar results.
    relevance_distance_threshold: float = float(
        os.getenv("RELEVANCE_DISTANCE_THRESHOLD", "1.1")
    )

    # ==========================================
    # CORS CONFIGURATION
    # ==========================================

    frontend_url: str = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    )

    # ==========================================
    # DOCUMENT DATA DIRECTORY
    # ==========================================

    data_dir: str = os.getenv(
        "DATA_DIR",
        str(BASE_DIR / "data")
    )

    # ==========================================
    # DOCUMENT CATEGORY MAPPING
    # ==========================================

    category_map = {
        "sample_1.pdf": "fixed_deposits_wealth",
        "sample_2.pdf": "payments_upi",
        "sample_3.pdf": "credit_cards",
        "sample_4.pdf": "savings_banking",
        "sample_5.pdf": "personal_loans",
        "sample_6.pdf": "kyc_security",
    }


# Create settings instance
settings = Settings()