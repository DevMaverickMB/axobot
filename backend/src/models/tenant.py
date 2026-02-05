"""
Tenant Models - Multi-tenant organization and widget configuration.
"""

from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import String, Boolean, DateTime, Text, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Tenant(Base):
    """
    Tenant model - represents a subscriber (website owner) of the platform.
    Each tenant has isolated data and configuration.
    """

    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    website_url: Mapped[Optional[str]] = mapped_column(String(500))
    api_key_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # Subscription & Billing
    plan: Mapped[str] = mapped_column(String(50), default="free")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Settings stored as JSON
    settings: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    widget_config: Mapped["WidgetConfig"] = relationship(
        back_populates="tenant",
        uselist=False,
        cascade="all, delete-orphan",
    )
    sessions: Mapped[list["Session"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
    )
    knowledge_sources: Mapped[list["KnowledgeSource"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
    )
    tools: Mapped[list["Tool"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
    )
    leads: Mapped[list["Lead"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
    )
    handoff_tickets: Mapped[list["HandoffTicket"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Tenant {self.name} ({self.id})>"


class WidgetConfig(Base):
    """
    Widget configuration for a tenant.
    Stores appearance and behavior settings for the embeddable widget.
    """

    __tablename__ = "widget_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        unique=True,
    )

    # Appearance
    primary_color: Mapped[str] = mapped_column(String(7), default="#4F46E5")
    secondary_color: Mapped[str] = mapped_column(String(7), default="#F3F4F6")
    position: Mapped[str] = mapped_column(String(20), default="bottom-right")
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500))
    bot_name: Mapped[str] = mapped_column(String(100), default="AI Assistant")

    # Content
    greeting: Mapped[str] = mapped_column(
        Text,
        default="Hi! How can I help you today?"
    )
    placeholder: Mapped[str] = mapped_column(
        String(255),
        default="Type your message..."
    )

    # Behavior
    system_prompt: Mapped[Optional[str]] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(10), default="en")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    show_sources: Mapped[bool] = mapped_column(Boolean, default=True)
    collect_feedback: Mapped[bool] = mapped_column(Boolean, default=True)

    # Advanced settings as JSON
    advanced_settings: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="widget_config")

    def __repr__(self) -> str:
        return f"<WidgetConfig for tenant {self.tenant_id}>"


# Forward references for type hints
from src.models.conversation import Session  # noqa: E402
from src.models.knowledge import KnowledgeSource  # noqa: E402
from src.models.tool import Tool  # noqa: E402
from src.models.lead import Lead, HandoffTicket  # noqa: E402
