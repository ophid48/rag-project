from app.rag.ingest import _chunk_text


def test_short_text_is_one_chunk():
    assert _chunk_text("hello", size=10, overlap=2) == ["hello"]


def test_chunks_overlap():
    chunks = _chunk_text("abcdefghij", size=4, overlap=1)
    assert chunks == ["abcd", "defg", "ghij", "j"]


def test_chunks_cover_whole_text():
    text = "".join(chr(97 + i % 26) for i in range(2500))
    chunks = _chunk_text(text)
    assert all(len(c) <= 1000 for c in chunks)
    assert chunks[0] == text[:1000]
    assert chunks[1].startswith(text[800:810])
    assert text.endswith(chunks[-1])


def test_empty_text_has_no_chunks():
    assert _chunk_text("") == []
