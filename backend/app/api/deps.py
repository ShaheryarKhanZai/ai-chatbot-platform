import hashlib
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.chat import APIKey
from app.models.user import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: UUID
    org_id: UUID
    role: str


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    payload = decode_token(credentials.credentials)
    if payload is None or payload.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    return CurrentUser(id=UUID(payload["sub"]), org_id=UUID(payload["org_id"]), role=payload["role"])


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != UserRole.ADMIN.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin privileges required")
    return user


@dataclass
class WidgetIdentity:
    org_id: UUID
    kb_id: UUID
    api_key_id: UUID


async def get_widget_identity(
    x_api_key: str = Header(..., alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
) -> WidgetIdentity:
    """
    Authenticates public-facing widget requests via an API key (not a JWT --
    anonymous website visitors have no user account). The key is stored
    hashed, same as a password, so a DB leak doesn't expose usable keys.
    """
    hashed = hashlib.sha256(x_api_key.encode()).hexdigest()
    result = await db.execute(select(APIKey).where(APIKey.hashed_key == hashed, APIKey.is_active.is_(True)))
    key = result.scalar_one_or_none()
    if key is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")
    return WidgetIdentity(org_id=key.org_id, kb_id=key.kb_id, api_key_id=key.id)
