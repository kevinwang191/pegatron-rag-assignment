"""Application settings loaded from environment variables."""

from pathlib import Path
from typing import Annotated

from pydantic import BeforeValidator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def resolve_backend_path(path: str | Path) -> Path:
    """Resolve storage paths relative to the backend/ directory."""
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = BACKEND_ROOT / resolved
    return resolved


def _parse_cors_origins(value: str | list[str]) -> list[str]:
    if isinstance(value, str):
        return [origin.strip() for origin in value.split(",") if origin.strip()]
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cors_origins: Annotated[
        list[str],
        NoDecode,
        BeforeValidator(_parse_cors_origins),
    ] = ["http://localhost:5173"]
    openai_api_key: str = ""
    embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"
    chroma_persist_dir: str = "storage/chroma"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    top_k: int = 5
    llm_max_context_tokens: int = 10000


settings = Settings()
