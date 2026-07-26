"""
Document ingestion pipeline: raw bytes in, searchable chunks out.

Runs as a FastAPI BackgroundTask today (see api/v1/documents.py). At
production scale this exact function body would move into a Celery task
unchanged -- it's already side-effect-isolated and idempotent per
document id, which is the roadmap item documented in docs/ROADMAP.md.
"""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.logging import get_logger
from app.models.knowledge import Chunk, Document, DocumentStatus
from app.rag.chunker import chunk_text
from app.rag.parsers import parse_document
from app.services.embedding_service import get_embedding_service

logger = get_logger("ingestion")

EMBED_BATCH_SIZE = 32


async def ingest_document(document_id: UUID, file_bytes: bytes, file_extension: str) -> None:
    """
    Entry point invoked from a background task. Opens its own DB session
    since it may outlive the request that triggered it.
    """
    async with AsyncSessionLocal() as db:
        document = await db.get(Document, document_id)
        if document is None:
            logger.error("ingest_document_not_found", document_id=str(document_id))
            return

        try:
            document.status = DocumentStatus.PROCESSING
            await db.commit()

            text = parse_document(file_bytes, file_extension)
            candidates = chunk_text(text)

            if not candidates:
                raise ValueError("Document produced zero chunks after splitting")

            embedder = get_embedding_service()
            all_embeddings: list[list[float]] = []
            for i in range(0, len(candidates), EMBED_BATCH_SIZE):
                batch = candidates[i : i + EMBED_BATCH_SIZE]
                vectors = await embedder.embed_texts([c.content for c in batch])
                all_embeddings.extend(vectors)

            for candidate, vector in zip(candidates, all_embeddings):
                db.add(
                    Chunk(
                        document_id=document.id,
                        kb_id=document.kb_id,
                        org_id=document.org_id,
                        chunk_index=candidate.index,
                        content=candidate.content,
                        token_count=candidate.token_count,
                        embedding=vector,
                    )
                )

            document.status = DocumentStatus.READY
            document.error_message = ""
            await db.commit()
            logger.info(
                "document_ingested",
                document_id=str(document_id),
                chunk_count=len(candidates),
            )

        except Exception as exc:  # noqa: BLE001
            await db.rollback()
            document = await db.get(Document, document_id)
            if document is not None:
                document.status = DocumentStatus.FAILED
                document.error_message = str(exc)[:1000]
                await db.commit()
            logger.error("document_ingestion_failed", document_id=str(document_id), error=str(exc))


async def reindex_document(db: AsyncSession, document_id: UUID) -> None:
    """Deletes existing chunks for a document so it can be re-ingested (new version)."""
    result = await db.execute(select(Chunk).where(Chunk.document_id == document_id))
    for chunk in result.scalars().all():
        await db.delete(chunk)
    await db.commit()
