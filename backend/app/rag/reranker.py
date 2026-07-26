"""
Cross-encoder reranking.

Hybrid search gets us a good candidate set fast, but bi-encoder / BM25
scores are still a rough approximation of true relevance. A cross-encoder
scores (query, chunk) pairs jointly, which is slower but far more accurate
-- so we only run it on the top ~8 candidates, not the whole corpus.

Loaded lazily and cached at module scope for the same reason as the
embedding model: load cost is real, request-time cost should not be.
"""
from functools import lru_cache

from app.core.config import settings
from app.rag.hybrid_retriever import RetrievedChunk


class Reranker:
    def __init__(self) -> None:
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        return self._model

    def rerank(
        self, query: str, candidates: list[RetrievedChunk], top_n: int | None = None
    ) -> list[tuple[RetrievedChunk, float]]:
        if not candidates:
            return []
        top_n = top_n or settings.RERANK_TOP_N
        model = self._get_model()
        pairs = [(query, c.content) for c in candidates]
        scores = model.predict(pairs)
        scored = list(zip(candidates, [float(s) for s in scores]))
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_n]


@lru_cache
def get_reranker() -> Reranker:
    return Reranker()
