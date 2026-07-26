"""
Hybrid retrieval: dense (pgvector cosine similarity) + sparse
(Postgres full-text search, which is a real BM25-family ranking via
ts_rank_cd) combined with Reciprocal Rank Fusion (RRF).

Why RRF instead of a weighted score blend: dense cosine scores and
full-text ts_rank scores live on completely different scales, so
averaging them directly is meaningless without careful calibration.
RRF sidesteps that by fusing on *rank position* instead of raw score,
which is the standard approach used in production hybrid-search systems.
"""
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings


@dataclass
class RetrievedChunk:
    chunk_id: UUID
    document_id: UUID
    content: str
    dense_rank: int | None
    sparse_rank: int | None
    rrf_score: float


RRF_K = 60  # standard smoothing constant from the RRF literature


async def _dense_search(
    db: AsyncSession, kb_id: UUID, query_embedding: list[float], top_k: int
) -> list[tuple[UUID, UUID, str]]:
    result = await db.execute(
        text(
            """
            SELECT id, document_id, content
            FROM chunks
            WHERE kb_id = :kb_id AND embedding IS NOT NULL
            ORDER BY embedding <=> (:query_embedding)::vector
            LIMIT :top_k
            """
        ),
        {"kb_id": str(kb_id), "query_embedding": str(query_embedding), "top_k": top_k},
    )
    return [(row.id, row.document_id, row.content) for row in result]


async def _sparse_search(
    db: AsyncSession, kb_id: UUID, query: str, top_k: int
) -> list[tuple[UUID, UUID, str]]:
    result = await db.execute(
        text(
            """
            SELECT id, document_id, content,
                   ts_rank_cd(to_tsvector('english', content), plainto_tsquery('english', :query)) AS rank
            FROM chunks
            WHERE kb_id = :kb_id
              AND to_tsvector('english', content) @@ plainto_tsquery('english', :query)
            ORDER BY rank DESC
            LIMIT :top_k
            """
        ),
        {"kb_id": str(kb_id), "query": query, "top_k": top_k},
    )
    return [(row.id, row.document_id, row.content) for row in result]


def fuse_rrf(
    dense_results: list[tuple[UUID, UUID, str]],
    sparse_results: list[tuple[UUID, UUID, str]],
    dense_weight: float,
    bm25_weight: float,
    top_k: int,
) -> list[RetrievedChunk]:
    """Pure, DB-free fusion step -- kept separate from the SQL calls so it's unit-testable."""
    dense_rank = {row[0]: i + 1 for i, row in enumerate(dense_results)}
    sparse_rank = {row[0]: i + 1 for i, row in enumerate(sparse_results)}

    content_by_id: dict[UUID, tuple[UUID, str]] = {}
    for cid, doc_id, content in dense_results + sparse_results:
        content_by_id[cid] = (doc_id, content)

    fused: list[RetrievedChunk] = []
    for cid, (doc_id, content) in content_by_id.items():
        d_rank = dense_rank.get(cid)
        s_rank = sparse_rank.get(cid)
        score = 0.0
        if d_rank is not None:
            score += dense_weight * (1.0 / (RRF_K + d_rank))
        if s_rank is not None:
            score += bm25_weight * (1.0 / (RRF_K + s_rank))
        fused.append(
            RetrievedChunk(
                chunk_id=cid,
                document_id=doc_id,
                content=content,
                dense_rank=d_rank,
                sparse_rank=s_rank,
                rrf_score=score,
            )
        )

    fused.sort(key=lambda c: c.rrf_score, reverse=True)
    return fused[:top_k]


async def hybrid_search(
    db: AsyncSession,
    kb_id: UUID,
    query: str,
    query_embedding: list[float],
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    top_k = top_k or settings.RETRIEVAL_TOP_K

    dense_results = await _dense_search(db, kb_id, query_embedding, top_k * 2)
    sparse_results = await _sparse_search(db, kb_id, query, top_k * 2)

    return fuse_rrf(dense_results, sparse_results, settings.DENSE_WEIGHT, settings.BM25_WEIGHT, top_k)
