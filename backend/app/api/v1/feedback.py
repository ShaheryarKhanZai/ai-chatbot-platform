from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import WidgetIdentity, get_widget_identity
from app.core.database import get_db
from app.models.chat import Feedback, Message
from app.schemas.chat import FeedbackRequest

router = APIRouter(prefix="/feedback", tags=["Feedback"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    payload: FeedbackRequest,
    identity: WidgetIdentity = Depends(get_widget_identity),
    db: AsyncSession = Depends(get_db),
):
    message = await db.get(Message, payload.message_id)
    if message is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")

    feedback = Feedback(message_id=payload.message_id, rating=payload.rating, comment=payload.comment)
    db.add(feedback)
    await db.commit()
    return {"status": "recorded"}
