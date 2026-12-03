import json

from app.llm import get_provider
from app.main import app
from tests.conftest import FakeLLM


def upload(client, name="notes.txt", content=b"Zorblat is a blue fruit that grows on Mars."):
    return client.post("/ingest", files={"file": (name, content)})


def read_events(response) -> list[dict]:
    return [json.loads(line[len("data: ") :]) for line in response.text.splitlines() if line.startswith("data: ")]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "llm_provider": "ollama"}


def test_ingest_stores_chunks(client):
    response = upload(client)
    assert response.status_code == 200
    assert response.json()["chunks_stored"] == 1


def test_ingest_strips_utf8_bom(client, fake_llm):
    assert upload(client, content="\ufeffhello".encode()).status_code == 200
    assert fake_llm.embedded == ["hello"]


def test_duplicate_upload_returns_409(client):
    assert upload(client).status_code == 200
    response = upload(client, name="renamed.txt")
    assert response.status_code == 409


def test_unsupported_extension_returns_400(client):
    assert upload(client, name="image.png").status_code == 400


def test_non_utf8_text_returns_400(client):
    response = upload(client, content="café".encode("cp1252"))
    assert response.status_code == 400
    assert "UTF-8" in response.json()["detail"]


def test_empty_file_returns_400(client, fake_llm):
    response = upload(client, content=b"  \n ")
    assert response.status_code == 400
    assert fake_llm.embedded == []


def test_too_large_file_returns_413(client):
    assert upload(client, content=b"a" * (20 * 1024 * 1024 + 1)).status_code == 413


def test_empty_question_returns_400(client):
    assert client.post("/query", json={"question": "  "}).status_code == 400


def test_query_streams_sources_then_tokens(client):
    upload(client)
    events = read_events(client.post("/query", json={"question": "What is zorblat?"}))

    assert [e["type"] for e in events] == ["sources", "token", "token", "token", "done"]
    assert events[0]["sources"][0]["metadata"]["filename"] == "notes.txt"
    # Newlines inside tokens must survive SSE framing.
    assert "".join(e["content"] for e in events if e["type"] == "token") == "Line one.\nLine two.\n\nDone [1]."


def test_query_reports_llm_errors(client):
    upload(client)
    app.dependency_overrides[get_provider] = lambda: FakeLLM(fail=True)
    events = read_events(client.post("/query", json={"question": "anything"}))

    assert events[-2] == {"type": "error", "message": "model crashed"}
    assert events[-1] == {"type": "done"}
