"""
Schema bootstrap.

For this MVP we create tables directly from the SQLAlchemy models rather
than maintaining Alembic migrations -- see docs/ROADMAP.md, which flags
Alembic-based versioned migrations as the first production hardening
step. This script is idempotent (CREATE IF NOT EXISTS everywhere) so it's
safe to run on every container start.
"""
import asyncio

from sqlalchemy import text

from app.core.database import Base, engine
from app.core.logging import get_logger

# Import models so they register on Base.metadata before create_all runs.
import app.models  # noqa: F401,E402

logger = get_logger("db_init")


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        # HNSW index for fast approximate nearest-neighbor search once the
        # corpus grows past a trivial size.
        await conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_chunks_embedding_hnsw "
                "ON chunks USING hnsw (embedding vector_cosine_ops)"
            )
        )
        await conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_chunks_fts "
                "ON chunks USING gin (to_tsvector('english', content))"
            )
        )
    logger.info("database_initialized")


if __name__ == "__main__":
    asyncio.run(init_db())
