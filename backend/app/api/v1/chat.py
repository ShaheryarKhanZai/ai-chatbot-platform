import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import WidgetIdentity, get_widget_identity
from app.core.database import get_db
from app.core.logging import get_logger
from app.models.chat import Chat, Message, MessageRole
from app.schemas.chat import ChatCreateRequest, ChatHistoryResponse, ChatResponse, MessageRequest, MessageResponse
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/chats", tags=["Chat"])
logger = get_logger("chat_api")


@router.post("", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
async def create_chat(
    payload: ChatCreateRequest,
    identity: WidgetIdentity = Depends(get_widget_identity),
    db: AsyncSession = Depends(get_db),
):
    if payload.kb_id != identity.kb_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This API key is not scoped to that knowledge base")
    chat = Chat(org_id=identity.org_id, kb_id=identity.kb_id, visitor_id=payload.visitor_id)
    db.add(chat)
    await db.commit()
    await db.refresh(chat)
    return chat


@router.get("/{chat_id}", response_model=ChatHistoryResponse)
async def get_chat_history(
    chat_id: uuid.UUID,
    identity: WidgetIdentity = Depends(get_widget_identity),
    db: AsyncSession = Depends(get_db),
):
    chat = await db.get(Chat, chat_id)
    if chat is None or chat.org_id != identity.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found")
    result = await db.execute(select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at))
    messages = result.scalars().all()
    return ChatHistoryResponse(
        chat=chat,
        messages=[
            MessageResponse(
                id=m.id,
                role=m.role.value,
                content=m.content,
                citations=m.citations,
                latency_ms=m.latency_ms,
                created_at=m.created_at,
            )
            for m in messages
        ],
    )


@router.post("/messages/stream")
async def stream_message(
    payload: MessageRequest,
    identity: WidgetIdentity = Depends(get_widget_identity),
    db: AsyncSession = Depends(get_db),
):
    """
    Server-Sent Events endpoint. Streams the grounded answer token-by-token,
    preceded by a `retrieval` event (so the UI can show "searching..." /
    which sources were pulled) and followed by a `done` event carrying
    the final citation list.
    """
    chat = await db.get(Chat, payload.chat_id)
    if chat is None or chat.org_id != identity.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found")

    user_message = Message(chat_id=chat.id, role=MessageRole.USER, content=payload.content)
    db.add(user_message)
    await db.commit()

    rag = get_rag_service()
    start = time.perf_counter()

    async def event_stream():
        full_text = ""
        citations: list[dict] = []
        retrieved_ids: list[str] = []
        try:
            async for event in rag.answer_stream(db, chat.kb_id, chat.id, payload.content):
                if event["type"] == "token":
                    full_text += event["text"]
                elif event["type"] == "done":
                    citations = event["citations"]
                    retrieved_ids = event.get("retrieved_chunk_ids", [])
                    full_text = event["full_text"]
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:  # noqa: BLE001
            logger.error("stream_failed", chat_id=str(chat.id), error=str(exc))
            yield f"data: {json.dumps({'type': 'error', 'message': 'The assistant hit an internal error. Please try again.'})}\n\n"
            return
        finally:
            if full_text:
                latency_ms = int((time.perf_counter() - start) * 1000)
                assistant_message = Message(
                    chat_id=chat.id,
                    role=MessageRole.ASSISTANT,
                    content=full_text,
                    citations=citations,
                    retrieved_chunk_ids=retrieved_ids,
                    latency_ms=latency_ms,
                )
                db.add(assistant_message)
                await db.commit()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
