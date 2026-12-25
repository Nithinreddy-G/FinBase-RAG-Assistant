from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str = ""
    llm_model: str = "gemini-1.5-flash"
    chroma_db_path: str = "./chroma_db"
    data_path: str = "./data"
    frontend_origin: str = "http://localhost:5173"
    chunk_size: int = 700
    chunk_overlap: int = 100
    top_k: int = 4
    relevance_threshold: float = 0.7

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
