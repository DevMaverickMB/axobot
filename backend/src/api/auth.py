"""
Authentication Endpoints
Handles session creation, user identification, and API key validation.
"""

from datetime import datetime, timedelta
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt

from src.core.config import settings
from src.core.database import get_db
from src.core.redis import session_cache
from src.models.tenant import Tenant
from src.models.conversation import Session


router = APIRouter()


# --- Schemas ---

class SessionCreateRequest(BaseModel):
    """Request to create an anonymous session."""
    tenant_id: str
    fingerprint: Optional[str] = None
    page_url: Optional[str] = None


class SessionResponse(BaseModel):
    """Session creation response."""
    session_id: str
    token: str
    expires_at: datetime


class IdentifyRequest(BaseModel):
    """Request to identify/upgrade a session with user info."""
    user_hash: str  # JWT signed by tenant's API key
    user_id: str
    email: Optional[EmailStr] = None
    name: Optional[str] = None
    metadata: Optional[dict] = None


class IdentifyResponse(BaseModel):
    """Identification response."""
    identified: bool
    user_id: str


class WidgetConfigResponse(BaseModel):
    """Widget configuration for a tenant."""
    tenant_id: str
    bot_name: str
    primary_color: str
    secondary_color: str
    position: str
    avatar_url: Optional[str]
    greeting: str
    placeholder: str
    language: str
    show_sources: bool
    collect_feedback: bool


# --- Helpers ---

def create_session_token(session_id: str, tenant_id: str) -> tuple[str, datetime]:
    """Create a JWT token for a session."""
    expires_at = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS)
    payload = {
        "session_id": session_id,
        "tenant_id": tenant_id,
        "exp": expires_at,
        "iat": datetime.utcnow(),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expires_at


def verify_session_token(token: str) -> dict:
    """Verify and decode a session token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_session(
    authorization: str = Header(..., alias="Authorization"),
    db: AsyncSession = Depends(get_db),
) -> Session:
    """Dependency to get current session from token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.replace("Bearer ", "")
    payload = verify_session_token(token)

    session = await db.get(Session, uuid.UUID(payload["session_id"]))
    if not session:
        raise HTTPException(status_code=401, detail="Session not found")

    return session


# --- Endpoints ---

@router.post("/session", response_model=SessionResponse)
async def create_session(
    request: SessionCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new anonymous session for a widget visitor.
    """
    # Verify tenant exists
    tenant = await db.execute(
        select(Tenant).where(Tenant.id == uuid.UUID(request.tenant_id))
    )
    tenant = tenant.scalar_one_or_none()

    if not tenant or not tenant.is_active:
        raise HTTPException(status_code=404, detail="Tenant not found or inactive")

    # Create session
    session = Session(
        tenant_id=tenant.id,
        fingerprint=request.fingerprint,
        extra_metadata={"page_url": request.page_url} if request.page_url else {},
    )
    db.add(session)
    await db.flush()

    # Generate token
    token, expires_at = create_session_token(str(session.id), str(tenant.id))

    # Cache session in Redis for fast lookup
    await session_cache.set(
        str(session.id),
        f"{tenant.id}",
        ttl=settings.JWT_EXPIRATION_HOURS * 3600,
    )

    return SessionResponse(
        session_id=str(session.id),
        token=token,
        expires_at=expires_at,
    )


@router.post("/identify", response_model=IdentifyResponse)
async def identify_user(
    request: IdentifyRequest,
    session: Session = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """
    Identify/upgrade an anonymous session with user information.
    The user_hash must be a JWT signed by the tenant's API key.
    """
    # In production, verify user_hash against tenant's API key
    # For now, we trust the provided user info

    session.user_id = request.user_id
    session.email = request.email
    session.name = request.name
    if request.metadata:
        session.extra_metadata = {**session.extra_metadata, **request.metadata}

    await db.flush()

    return IdentifyResponse(
        identified=True,
        user_id=request.user_id,
    )


@router.get("/config/{tenant_id}", response_model=WidgetConfigResponse)
async def get_widget_config(
    tenant_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get widget configuration for a tenant.
    This is a public endpoint called by the widget loader.
    """
    from src.models.tenant import WidgetConfig

    result = await db.execute(
        select(WidgetConfig).where(WidgetConfig.tenant_id == uuid.UUID(tenant_id))
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(status_code=404, detail="Widget config not found")

    if not config.enabled:
        raise HTTPException(status_code=403, detail="Widget is disabled")

    return WidgetConfigResponse(
        tenant_id=tenant_id,
        bot_name=config.bot_name,
        primary_color=config.primary_color,
        secondary_color=config.secondary_color,
        position=config.position,
        avatar_url=config.avatar_url,
        greeting=config.greeting,
        placeholder=config.placeholder,
        language=config.language,
        show_sources=config.show_sources,
        collect_feedback=config.collect_feedback,
    )
