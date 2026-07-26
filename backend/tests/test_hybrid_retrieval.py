import uuid

from app.rag.hybrid_retriever import fuse_rrf

DOC = uuid.uuid4()


def _row(cid, doc_id=DOC, content="text"):
    return (cid, doc_id, content)


def test_chunk_ranked_first_in_both_lists_wins():
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    dense = [_row(a), _row(b), _row(c)]
    sparse = [_row(a), _row(c), _row(b)]

    fused = fuse_rrf(dense, sparse, dense_weight=0.5, bm25_weight=0.5, top_k=3)

    assert fused[0].chunk_id == a  # ranked #1 in both signals


def test_chunk_present_in_only_one_signal_still_included():
    a, b = uuid.uuid4(), uuid.uuid4()
    dense = [_row(a)]
    sparse = [_row(b)]

    fused = fuse_rrf(dense, sparse, dense_weight=0.6, bm25_weight=0.4, top_k=5)

    ids = {c.chunk_id for c in fused}
    assert a in ids and b in ids


def test_dense_weight_parameter_controls_dense_only_vs_sparse_only_ranking():
    a, b = uuid.uuid4(), uuid.uuid4()
    # a: dense rank 1 only. b: sparse rank 1 only. Isolate the weight's effect
    # by keeping both candidates single-signal (a chunk that appears in BOTH
    # signals legitimately outranks either, by RRF design -- that's covered
    # by test_chunk_ranked_first_in_both_lists_wins above).
    dense = [_row(a)]
    sparse = [_row(b)]

    dense_favored = fuse_rrf(dense, sparse, dense_weight=0.9, bm25_weight=0.1, top_k=2)
    sparse_favored = fuse_rrf(dense, sparse, dense_weight=0.1, bm25_weight=0.9, top_k=2)

    assert dense_favored[0].chunk_id == a
    assert sparse_favored[0].chunk_id == b


def test_top_k_truncates_result_set():
    rows = [_row(uuid.uuid4()) for _ in range(10)]
    fused = fuse_rrf(rows, [], dense_weight=1.0, bm25_weight=0.0, top_k=3)
    assert len(fused) == 3


def test_empty_inputs_return_empty_list():
    assert fuse_rrf([], [], 0.5, 0.5, top_k=5) == []
