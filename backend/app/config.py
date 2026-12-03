from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Load backend/.env regardless of the directory the server is started from.
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.1"
    ollama_embed_model: str = "nomic-embed-text"

    chroma_path: str = "./chroma_data"
    chroma_collection: str = "documents"

    cors_origins: str = "http://localhost:3000"

    @property
    def chroma_dir(self) -> Path:
        """Chroma directory; relative paths are resolved against backend/."""
        path = Path(self.chroma_path)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
