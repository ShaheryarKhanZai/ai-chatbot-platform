from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.database import get_db
from app.models.chat import Chat, Feedback, Message, MessageRole
from app.models.knowledge import Chunk, Document, KnowledgeBase
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def overview(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Powers the admin dashboard's top-line counters and 14-day chat volume chart."""
    org_id = current.org_id

    kb_count = (
        await db.execute(select(func.count(KnowledgeBase.id)).where(KnowledgeBase.org_id == org_id))
    ).scalar_one()
    doc_count = (
        await db.execute(select(func.count(Document.id)).where(Document.org_id == org_id))
    ).scalar_one()
    chunk_count = (
        await db.execute(select(func.count(Chunk.id)).where(Chunk.org_id == org_id))
    ).scalar_one()
    user_count = (await db.execute(select(func.count(User.id)).where(User.org_id == org_id))).scalar_one()
    chat_count = (await db.execute(select(func.count(Chat.id)).where(Chat.org_id == org_id))).scalar_one()

    message_count = (
        await db.execute(
            select(func.count(Message.id))
            .join(Chat, Chat.id == Message.chat_id)
            .where(Chat.org_id == org_id, Message.role == MessageRole.ASSISTANT)
        )
    ).scalar_one()

    thumbs_up = (
        await db.execute(
            select(func.count(Feedback.id))
            .join(Message, Message.id == Feedback.message_id)
            .join(Chat, Chat.id == Message.chat_id)
            .where(Chat.org_id == org_id, Feedback.rating == 1)
        )
    ).scalar_one()
    thumbs_down = (
        await db.execute(
            select(func.count(Feedback.id))
            .join(Message, Message.id == Feedback.message_id)
            .join(Chat, Chat.id == Message.chat_id)
            .where(Chat.org_id == org_id, Feedback.rating == -1)
        )
    ).scalar_one()

    avg_latency = (
        await db.execute(
            select(func.avg(Message.latency_ms))
            .join(Chat, Chat.id == Message.chat_id)
            .where(Chat.org_id == org_id, Message.role == MessageRole.ASSISTANT)
        )
    ).scalar_one() or 0

    since = datetime.now(timezone.utc) - timedelta(days=14)
    daily_result = await db.execute(
        select(func.date(Chat.created_at), func.count(Chat.id))
        .where(Chat.org_id == org_id, Chat.created_at >= since)
        .group_by(func.date(Chat.created_at))
        .order_by(func.date(Chat.created_at))
    )
    chats_by_day = [{"date": str(d), "count": c} for d, c in daily_result.all()]

    return {
        "documents": doc_count,
        "chunks": chunk_count,
        "knowledge_bases": kb_count,
        "users": user_count,
        "chats": chat_count,
        "assistant_messages": message_count,
        "thumbs_up": thumbs_up,
        "thumbs_down": thumbs_down,
        "avg_response_latency_ms": round(float(avg_latency), 1),
        "chats_by_day": chats_by_day,
    }


@router.get("/recent-chats")
async def recent_chats(
    limit: int = 20, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Chat).where(Chat.org_id == current.org_id).order_by(Chat.created_at.desc()).limit(limit)
    )
    chats = result.scalars().all()
    return [
        {"id": str(c.id), "title": c.title, "visitor_id": c.visitor_id, "created_at": c.created_at.isoformat()}
        for c in chats
    ]
