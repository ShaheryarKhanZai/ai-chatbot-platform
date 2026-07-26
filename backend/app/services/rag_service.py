"""
The RAG pipeline orchestrator. This is the heart of the product:

  user question
    -> query rewrite (resolve pronouns/context using chat history)
    -> embed rewritten query
    -> hybrid search (dense pgvector + sparse full-text, RRF fused)
    -> cross-encoder rerank (context compression to the N best passages)
    -> grounded generation (LLM answers ONLY from those passages, streamed)
    -> citation extraction (map [n] markers back to source chunks/documents)

Every stage is a separate, independently testable function/module --
this class just sequences them and handles the conversational-memory
bookkeeping (short-term = recent turns, long-term = rolling summary).
"""
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.chat import Message, MessageRole
from app.models.knowledge import Document
from app.rag.hybrid_retriever import RetrievedChunk, hybrid_search
from app.rag.prompts import (
    ANSWER_SYSTEM,
    QUERY_REWRITE_SYSTEM,
    build_answer_prompt,
    build_query_rewrite_prompt,
)
from app.rag.reranker import get_reranker
from app.services.embedding_service import get_embedding_service
from app.services.llm_service import get_llm_service

logger = get_logger("rag")

MAX_HISTORY_TURNS = 10


@dataclass
class RAGResult:
    answer_text: str = ""
    citations: list[dict] = field(default_factory=list)
    retrieved_chunk_ids: list[str] = field(default_factory=list)
    rewritten_query: str = ""


class RAGService:
    def __init__(self) -> None:
        self.embedder = get_embedding_service()
        self.llm = get_llm_service()
        self.reranker = get_reranker()

    async def _get_history(self, db: AsyncSession, chat_id: UUID) -> list[dict]:
        result = await db.execute(
            select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at)
        )
        messages = result.scalars().all()
        return [{"role": m.role.value, "content": m.content} for m in messages[-MAX_HISTORY_TURNS:]]

    async def _rewrite_query(self, history: list[dict], latest_message: str) -> str:
        if not history:
            return latest_message
        try:
            rewritten = await self.llm.complete(
                QUERY_REWRITE_SYSTEM, build_query_rewrite_prompt(history, latest_message)
            )
            return rewritten.strip() or latest_message
        except Exception:  # noqa: BLE001
            logger.warning("query_rewrite_failed_falling_back_to_raw_message")
            return latest_message

    async def _rerank_and_compress(
        self, query: str, candidates: list[RetrievedChunk]
    ) -> list[RetrievedChunk]:
        if not candidates:
            return []
        try:
            reranked = self.reranker.rerank(query, candidates)
            return [c for c, _score in reranked]
        except Exception:  # noqa: BLE001
            # Reranker model failed to load (e.g. no internet in an air-gapped
            # deploy) -- degrade gracefully to the RRF-fused order instead of
            # failing the whole request.
            logger.warning("reranker_unavailable_using_hybrid_order")
            return candidates[: len(candidates)]

    async def _resolve_citations(
        self, db: AsyncSession, answer_text: str, passages: list[RetrievedChunk]
    ) -> list[dict]:
        cited_indices = {int(n) for n in re.findall(r"\[(\d+)\]", answer_text)}
        if not cited_indices:
            return []

        doc_ids = list({p.document_id for p in passages})
        result = await db.execute(select(Document).where(Document.id.in_(doc_ids)))
        titles = {d.id: d.title for d in result.scalars().all()}

        citations = []
        for idx in sorted(cited_indices):
            if 1 <= idx <= len(passages):
                p = passages[idx - 1]
                citations.append(
                    {
                        "chunk_id": str(p.chunk_id),
                        "document_id": str(p.document_id),
                        "document_title": titles.get(p.document_id, "Untitled"),
                        "snippet": p.content[:280],
                        "score": round(p.rrf_score, 4),
                    }
                )
        return citations

    async def answer_stream(
        self, db: AsyncSession, kb_id: UUID, chat_id: UUID, question: str
    ) -> AsyncIterator[dict]:
        """
        Async generator yielding SSE-ready event dicts:
          {"type": "retrieval", "chunk_ids": [...]}
          {"type": "token", "text": "..."}
          {"type": "done", "citations": [...], "full_text": "..."}
        """
        history = await self._get_history(db, chat_id)

        rewritten_query = await self._rewrite_query(history, question)
        query_embedding = await self.embedder.embed_query(rewritten_query)

        candidates = await hybrid_search(db, kb_id, rewritten_query, query_embedding)
        passages = await self._rerank_and_compress(rewritten_query, candidates)

        yield {"type": "retrieval", "chunk_ids": [str(p.chunk_id) for p in passages]}

        if not passages:
            fallback = (
                "I don't have information about that in the knowledge base yet. "
                "Could you rephrase, or would you like me to connect you with support?"
            )
            yield {"type": "token", "text": fallback}
            yield {"type": "done", "citations": [], "full_text": fallback}
            return

        prompt = build_answer_prompt(question, [p.content for p in passages])

        full_text = ""
        async for token in self.llm.stream(ANSWER_SYSTEM, prompt):
            full_text += token
            yield {"type": "token", "text": token}

        citations = await self._resolve_citations(db, full_text, passages)
        yield {
            "type": "done",
            "citations": citations,
            "full_text": full_text,
            "retrieved_chunk_ids": [str(p.chunk_id) for p in passages],
        }


_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
