import hashlib
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_admin
from app.core.database import get_db
from app.models.chat import APIKey
from app.models.knowledge import KnowledgeBase

router = APIRouter(prefix="/api-keys", tags=["API Keys"])


class APIKeyCreateRequest(BaseModel):
    kb_id: uuid.UUID
    name: str = "Default key"
    allowed_origins: list[str] = []


class APIKeyCreateResponse(BaseModel):
    id: uuid.UUID
    name: str
    key: str  # returned ONCE at creation time, never again
    key_prefix: str


class APIKeyResponse(BaseModel):
    id: uuid.UUID
    name: str
    key_prefix: str
    kb_id: uuid.UUID
    is_active: bool

    model_config = {"from_attributes": True}


@router.post("", response_model=APIKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    payload: APIKeyCreateRequest,
    current: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    kb = await db.get(KnowledgeBase, payload.kb_id)
    if kb is None or kb.org_id != current.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Knowledge base not found")

    raw_key = f"wck_{secrets.token_urlsafe(32)}"
    hashed = hashlib.sha256(raw_key.encode()).hexdigest()

    key = APIKey(
        org_id=current.org_id,
        kb_id=payload.kb_id,
        name=payload.name,
        key_prefix=raw_key[:12],
        hashed_key=hashed,
        allowed_origins=payload.allowed_origins,
    )
    db.add(key)
    await db.commit()
    await db.refresh(key)

    return APIKeyCreateResponse(id=key.id, name=key.name, key=raw_key, key_prefix=key.key_prefix)


@router.get("", response_model=list[APIKeyResponse])
async def list_api_keys(current: CurrentUser = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(APIKey).where(APIKey.org_id == current.org_id))
    return result.scalars().all()


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: uuid.UUID, current: CurrentUser = Depends(require_admin), db: AsyncSession = Depends(get_db)
):
    key = await db.get(APIKey, key_id)
    if key is None or key.org_id != current.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "API key not found")
    key.is_active = False
    await db.commit()
