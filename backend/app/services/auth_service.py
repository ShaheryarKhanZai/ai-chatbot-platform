import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.models.user import Organization, User, UserRole
from app.schemas.auth import RegisterRequest, TokenResponse


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "org"


async def register_org_and_admin(db: AsyncSession, payload: RegisterRequest) -> tuple[User, TokenResponse]:
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none() is not None:
        raise ValueError("An account with this email already exists")

    base_slug = _slugify(payload.org_name)
    slug = base_slug
    suffix = 1
    while (await db.execute(select(Organization).where(Organization.slug == slug))).scalar_one_or_none():
        suffix += 1
        slug = f"{base_slug}-{suffix}"

    org = Organization(name=payload.org_name, slug=slug)
    db.add(org)
    await db.flush()  # get org.id without committing yet

    user = User(
        org_id=org.id,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=UserRole.ADMIN,  # first user in a new org is always the admin
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    tokens = TokenResponse(
        access_token=create_access_token(user.id, org.id, user.role.value),
        refresh_token=create_refresh_token(user.id),
    )
    return user, tokens


async def authenticate(db: AsyncSession, email: str, password: str) -> tuple[User, TokenResponse]:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise ValueError("Invalid email or password")
    if not user.is_active:
        raise ValueError("This account has been deactivated")

    tokens = TokenResponse(
        access_token=create_access_token(user.id, user.org_id, user.role.value),
        refresh_token=create_refresh_token(user.id),
    )
    return user, tokens
