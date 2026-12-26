from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    llm_model: str = "gemini-1.5-flash"
    chroma_db_path: str = str(BASE_DIR / "chroma_db")
    data_path: str = str(BASE_DIR / "data")
    frontend_origin: str = "http://localhost:5173"
    frontend_origins: str = ""
    chunk_size: int = 700
    chunk_overlap: int = 100
    top_k: int = 4
    relevance_threshold: float = 0.45
    min_relevance_threshold: float = 0.32

    def model_post_init(self, __context: object) -> None:
        self.chroma_db_path = self._resolve_path(self.chroma_db_path)
        self.data_path = self._resolve_path(self.data_path)

    @staticmethod
    def _resolve_path(value: str) -> str:
        path = Path(value).expanduser()
        return str(path if path.is_absolute() else BASE_DIR / path)

    def allowed_origins(self) -> List[str]:
        values = self.frontend_origins or self.frontend_origin
        return [origin.strip().rstrip("/") for origin in values.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
