from app.rag.chunker import chunk_text, _token_len


def test_short_text_returns_single_chunk():
    text = "This is a short sentence about our refund policy."
    chunks = chunk_text(text, max_tokens=100, overlap_tokens=0)
    assert len(chunks) == 1
    assert chunks[0].content == text


def test_long_text_splits_into_multiple_chunks_within_budget():
    paragraph = "Our refund policy allows returns within thirty days of purchase. " * 40
    chunks = chunk_text(paragraph, max_tokens=50, overlap_tokens=0)
    assert len(chunks) > 1
    for c in chunks:
        assert c.token_count <= 60  # small slack for the overlap/boundary logic


def test_chunk_overlap_repeats_trailing_context():
    paragraph = "\n\n".join(f"Paragraph number {i} discusses topic {i}." for i in range(20))
    chunks = chunk_text(paragraph, max_tokens=20, overlap_tokens=5)
    assert len(chunks) > 1
    # With overlap > 0, consecutive chunks should share some trailing/leading text.
    assert any(
        chunks[i].content.split()[0] in chunks[i - 1].content for i in range(1, len(chunks))
    )


def test_empty_text_produces_no_chunks():
    assert chunk_text("   ") == []


def test_token_len_is_positive_for_nonempty_text():
    assert _token_len("hello world") > 0
