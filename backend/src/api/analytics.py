"""
Analytics Endpoints
Provides conversation analytics and insights.
"""

from datetime import datetime, timedelta
from typing import Optional, List
import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
import structlog

from src.core.database import get_db
from src.models.conversation import Conversation, Message, Feedback


router = APIRouter()
logger = structlog.get_logger()


# --- Schemas ---

class PeriodSchema(BaseModel):
    """Time period for analytics."""
    start: datetime
    end: datetime


class MetricsSchema(BaseModel):
    """Core metrics."""
    total_conversations: int
    total_messages: int
    avg_messages_per_conversation: float
    resolution_rate: float
    avg_response_time_ms: Optional[float]
    handoff_rate: float
    satisfaction_score: Optional[float]


class TopQuerySchema(BaseModel):
    """Frequently asked query."""
    query: str
    count: int


class AnalyticsResponse(BaseModel):
    """Full analytics response."""
    period: PeriodSchema
    metrics: MetricsSchema
    top_queries: List[TopQuerySchema]
    unanswered_queries: List[TopQuerySchema]


class ConversationTrendSchema(BaseModel):
    """Daily conversation trend."""
    date: str
    conversations: int
    messages: int


class SatisfactionBreakdownSchema(BaseModel):
    """Satisfaction rating breakdown."""
    positive: int
    negative: int
    total: int
    score: float


# --- Endpoints ---

@router.get("/conversations", response_model=AnalyticsResponse)
async def get_conversation_analytics(
    tenant_id: str = Query(...),
    period: str = Query("7d", regex="^(1d|7d|30d|90d)$"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get conversation analytics for a tenant.

    Periods: 1d, 7d, 30d, 90d
    """
    # Calculate date range
    period_days = {"1d": 1, "7d": 7, "30d": 30, "90d": 90}
    days = period_days[period]
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    tenant_uuid = uuid.UUID(tenant_id)

    # Get total conversations
    conv_result = await db.execute(
        select(func.count(Conversation.id)).where(
            and_(
                Conversation.tenant_id == tenant_uuid,
                Conversation.started_at >= start_date,
            )
        )
    )
    total_conversations = conv_result.scalar() or 0

    # Get total messages
    msg_result = await db.execute(
        select(func.count(Message.id)).where(
            and_(
                Message.conversation_id.in_(
                    select(Conversation.id).where(
                        and_(
                            Conversation.tenant_id == tenant_uuid,
                            Conversation.started_at >= start_date,
                        )
                    )
                ),
                Message.created_at >= start_date,
            )
        )
    )
    total_messages = msg_result.scalar() or 0

    # Calculate averages
    avg_messages = total_messages / total_conversations if total_conversations > 0 else 0

    # Get resolution stats
    resolved_result = await db.execute(
        select(func.count(Conversation.id)).where(
            and_(
                Conversation.tenant_id == tenant_uuid,
                Conversation.started_at >= start_date,
                Conversation.resolution_type == "bot",
            )
        )
    )
    resolved_count = resolved_result.scalar() or 0
    resolution_rate = resolved_count / total_conversations if total_conversations > 0 else 0

    # Get handoff stats
    handoff_result = await db.execute(
        select(func.count(Conversation.id)).where(
            and_(
                Conversation.tenant_id == tenant_uuid,
                Conversation.started_at >= start_date,
                Conversation.status == "handed_off",
            )
        )
    )
    handoff_count = handoff_result.scalar() or 0
    handoff_rate = handoff_count / total_conversations if total_conversations > 0 else 0

    # Get average response time
    latency_result = await db.execute(
        select(func.avg(Message.latency_ms)).where(
            and_(
                Message.conversation_id.in_(
                    select(Conversation.id).where(
                        Conversation.tenant_id == tenant_uuid
                    )
                ),
                Message.role == "assistant",
                Message.latency_ms.isnot(None),
                Message.created_at >= start_date,
            )
        )
    )
    avg_response_time = latency_result.scalar()

    # Get satisfaction score
    feedback_result = await db.execute(
        select(
            func.count(Feedback.id).filter(Feedback.rating == "positive").label("positive"),
            func.count(Feedback.id).label("total"),
        ).where(
            and_(
                Feedback.conversation_id.in_(
                    select(Conversation.id).where(
                        Conversation.tenant_id == tenant_uuid
                    )
                ),
                Feedback.created_at >= start_date,
            )
        )
    )
    feedback_row = feedback_result.one()
    positive_feedback = feedback_row.positive or 0
    total_feedback = feedback_row.total or 0
    satisfaction_score = (positive_feedback / total_feedback * 5) if total_feedback > 0 else None

    # Get query analysis
    from collections import Counter

    # Get user messages for query analysis
    msg_query_result = await db.execute(
        select(Message.content).where(
            and_(
                Message.conversation_id.in_(
                    select(Conversation.id).where(
                        and_(
                            Conversation.tenant_id == tenant_uuid,
                            Conversation.started_at >= start_date,
                        )
                    )
                ),
                Message.role == "user",
            )
        )
    )
    user_messages = msg_query_result.scalars().all()

    # Count query occurrences
    query_counts = Counter()
    for content in user_messages:
        normalized = content.lower().strip() if content else ""
        if len(normalized) > 5:
            query_counts[normalized] += 1

    top_queries = [
        TopQuerySchema(query=query[:100], count=count)
        for query, count in query_counts.most_common(10)
    ]

    return AnalyticsResponse(
        period=PeriodSchema(start=start_date, end=end_date),
        metrics=MetricsSchema(
            total_conversations=total_conversations,
            total_messages=total_messages,
            avg_messages_per_conversation=round(avg_messages, 1),
            resolution_rate=round(resolution_rate, 2),
            avg_response_time_ms=round(avg_response_time) if avg_response_time else None,
            handoff_rate=round(handoff_rate, 2),
            satisfaction_score=round(satisfaction_score, 1) if satisfaction_score else None,
        ),
        top_queries=top_queries,
        unanswered_queries=[],  # Computed separately via dashboard API
    )


@router.get("/trends", response_model=List[ConversationTrendSchema])
async def get_conversation_trends(
    tenant_id: str = Query(...),
    period: str = Query("7d", regex="^(7d|30d|90d)$"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get daily conversation trends.
    """
    period_days = {"7d": 7, "30d": 30, "90d": 90}
    days = period_days[period]

    # Generate date series and get counts
    trends = []
    for i in range(days):
        date = datetime.utcnow().date() - timedelta(days=days - i - 1)
        start = datetime.combine(date, datetime.min.time())
        end = datetime.combine(date, datetime.max.time())

        conv_count = await db.execute(
            select(func.count(Conversation.id)).where(
                and_(
                    Conversation.tenant_id == uuid.UUID(tenant_id),
                    Conversation.started_at >= start,
                    Conversation.started_at <= end,
                )
            )
        )

        msg_count = await db.execute(
            select(func.count(Message.id)).where(
                and_(
                    Message.conversation_id.in_(
                        select(Conversation.id).where(
                            Conversation.tenant_id == uuid.UUID(tenant_id)
                        )
                    ),
                    Message.created_at >= start,
                    Message.created_at <= end,
                )
            )
        )

        trends.append(ConversationTrendSchema(
            date=date.isoformat(),
            conversations=conv_count.scalar() or 0,
            messages=msg_count.scalar() or 0,
        ))

    return trends


@router.get("/satisfaction", response_model=SatisfactionBreakdownSchema)
async def get_satisfaction_breakdown(
    tenant_id: str = Query(...),
    period: str = Query("30d", regex="^(7d|30d|90d)$"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get satisfaction rating breakdown.
    """
    period_days = {"7d": 7, "30d": 30, "90d": 90}
    days = period_days[period]
    start_date = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(
            func.count(Feedback.id).filter(Feedback.rating == "positive").label("positive"),
            func.count(Feedback.id).filter(Feedback.rating == "negative").label("negative"),
            func.count(Feedback.id).label("total"),
        ).where(
            and_(
                Feedback.conversation_id.in_(
                    select(Conversation.id).where(
                        Conversation.tenant_id == uuid.UUID(tenant_id)
                    )
                ),
                Feedback.created_at >= start_date,
            )
        )
    )

    row = result.one()
    positive = row.positive or 0
    negative = row.negative or 0
    total = row.total or 0
    score = (positive / total) if total > 0 else 0

    return SatisfactionBreakdownSchema(
        positive=positive,
        negative=negative,
        total=total,
        score=round(score * 100, 1),
    )
