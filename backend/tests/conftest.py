from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.llm import get_provider
from app.llm.base import ChatMessage, LLMProvider
from app.main import app


class FakeLLM(LLMProvider):
    """Deterministic stand-in for Ollama so tests run without a model."""

    def __init__(self, reply: list[str] | None = None, fail: bool = False) -> None:
        self.reply = reply if reply is not None else ["Line one.\n", "Line two.\n\n", "Done [1]."]
        self.fail = fail
        self.embedded: list[str] = []

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.embedded.extend(texts)
        return [[float(len(t) % 7), 1.0, 0.5] for t in texts]

    async def stream_chat(self, messages: list[ChatMessage]) -> AsyncIterator[str]:
        if self.fail:
            raise RuntimeError("model crashed")
        for piece in self.reply:
            yield piece


@pytest.fixture(autouse=True)
def isolated_chroma(tmp_path, monkeypatch):
    """Point every test at its own empty Chroma directory."""
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def client(fake_llm):
    app.dependency_overrides[get_provider] = lambda: fake_llm
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
