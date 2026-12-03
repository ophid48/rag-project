from app.config import get_settings
from app.llm.base import LLMProvider
from app.llm.ollama import OllamaProvider


def get_provider() -> LLMProvider:
    """Return the LLM provider selected by LLM_PROVIDER."""
    settings = get_settings()
    if settings.llm_provider == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            chat_model=settings.ollama_chat_model,
            embed_model=settings.ollama_embed_model,
        )
    raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


__all__ = ["LLMProvider", "get_provider"]
