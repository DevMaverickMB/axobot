"""
Tool Models - Actions and integrations for tenants.
"""

from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import String, Boolean, DateTime, Text, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Tool(Base):
    """
    Tool model - represents an action/integration that the AI can execute.
    Examples: book_demo, capture_lead, check_order, custom_webhook
    """

    __tablename__ = "tools"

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

    # Tool definition
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    tool_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,  # native, webhook, calendly, hubspot, slack, custom
    )

    # OpenAI function calling schema
    parameters_schema: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Tool configuration (API URL, auth, etc.)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Behavior
    confirmation_required: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmation_message: Mapped[Optional[str]] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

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
    tenant: Mapped["Tenant"] = relationship(back_populates="tools")

    def to_openai_function(self) -> dict:
        """Convert to OpenAI function calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description or f"Execute {self.name}",
                "parameters": self.parameters_schema,
            }
        }

    def __repr__(self) -> str:
        return f"<Tool {self.name} ({self.tool_type})>"


# Forward reference
from src.models.tenant import Tenant  # noqa: E402, F401
