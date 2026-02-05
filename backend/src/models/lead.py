"""
Lead Models - Captured leads and handoff tickets.
"""

from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import String, DateTime, Text, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Lead(Base):
    """
    Lead model - visitor information captured through the chatbot.
    """

    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        index=True,
    )
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Lead info
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    name: Mapped[Optional[str]] = mapped_column(String(255))
    company: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    message: Mapped[Optional[str]] = mapped_column(Text)

    # Source tracking
    source: Mapped[str] = mapped_column(
        String(50),
        default="chatbot",  # chatbot, form, api
    )
    page_url: Mapped[Optional[str]] = mapped_column(String(500))

    # Status
    status: Mapped[str] = mapped_column(
        String(20),
        default="new",  # new, contacted, qualified, converted, lost
    )

    # Extra data
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)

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
    tenant: Mapped["Tenant"] = relationship(back_populates="leads")

    def __repr__(self) -> str:
        return f"<Lead {self.email}>"


class HandoffTicket(Base):
    """
    Handoff ticket model - tracks requests to connect with human agents.
    """

    __tablename__ = "handoff_tickets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        index=True,
    )
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Ticket info
    reason: Mapped[Optional[str]] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(
        String(20),
        default="medium",  # low, medium, high, urgent
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",  # pending, assigned, in_progress, resolved, cancelled
    )

    # Assignment
    assigned_to: Mapped[Optional[str]] = mapped_column(String(255))  # Agent ID/email
    external_ticket_id: Mapped[Optional[str]] = mapped_column(String(255))  # Zendesk/Intercom ID

    # Visitor info (cached for quick access)
    visitor_email: Mapped[Optional[str]] = mapped_column(String(255))
    visitor_name: Mapped[Optional[str]] = mapped_column(String(255))

    # Context
    conversation_summary: Mapped[Optional[str]] = mapped_column(Text)
    extra_metadata: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="handoff_tickets")

    def __repr__(self) -> str:
        return f"<HandoffTicket {self.id} ({self.status})>"


# Forward reference
from src.models.tenant import Tenant  # noqa: E402, F401
