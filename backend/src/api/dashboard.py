"""
Dashboard API Endpoints
Admin functionality for tenant dashboard - conversations, leads, analytics.
"""

from datetime import datetime, timedelta
from typing import Optional, List
import uuid
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, or_
from sqlalchemy.orm import selectinload
import structlog

from src.core.database import get_db
from src.models.tenant import Tenant, WidgetConfig
from src.models.conversation import Session, Conversation, Message, Feedback
from src.models.knowledge import KnowledgeSource, CrawlJob
from src.models.lead import Lead, HandoffTicket
from src.models.tool import Tool


router = APIRouter()
logger = structlog.get_logger()


# --- Schemas ---

class SessionSchema(BaseModel):
    """Visitor session info."""
    id: str
    fingerprint: Optional[str]
    user_id: Optional[str]
    email: Optional[str]
    name: Optional[str]
    created_at: datetime
    last_seen_at: datetime


class MessageSchema(BaseModel):
    """Chat message."""
    id: str
    role: str
    content: str
    sources: List[dict] = []
    tool_calls: List[dict] = []
    latency_ms: Optional[int]
    created_at: datetime


class ConversationListSchema(BaseModel):
    """Conversation list item."""
    id: str
    session_id: str
    status: str
    started_at: datetime
    ended_at: Optional[datetime]
    message_count: int
    last_message: Optional[str]
    visitor_email: Optional[str]
    visitor_name: Optional[str]
    resolution_type: Optional[str]
    satisfaction_rating: Optional[int]


class ConversationDetailSchema(BaseModel):
    """Full conversation details."""
    id: str
    session: SessionSchema
    status: str
    started_at: datetime
    ended_at: Optional[datetime]
    resolution_type: Optional[str]
    satisfaction_rating: Optional[int]
    messages: List[MessageSchema]
    metadata: dict = {}


class LeadSchema(BaseModel):
    """Lead information."""
    id: str
    email: str
    name: Optional[str]
    company: Optional[str]
    phone: Optional[str]
    message: Optional[str]
    source: str
    page_url: Optional[str]
    status: str
    created_at: datetime


class HandoffTicketSchema(BaseModel):
    """Handoff ticket."""
    id: str
    session_id: Optional[str]
    conversation_id: Optional[str]
    reason: Optional[str]
    priority: str
    status: str
    assigned_to: Optional[str]
    visitor_email: Optional[str]
    visitor_name: Optional[str]
    conversation_summary: Optional[str]
    created_at: datetime
    assigned_at: Optional[datetime]
    resolved_at: Optional[datetime]


class KnowledgeSourceSchema(BaseModel):
    """Knowledge source."""
    id: str
    source_type: str
    url: Optional[str]
    title: Optional[str]
    filename: Optional[str]
    status: str
    chunk_count: int
    last_indexed_at: Optional[datetime]
    created_at: datetime


class ToolSchema(BaseModel):
    """Tool configuration."""
    id: str
    name: str
    description: Optional[str]
    tool_type: str
    enabled: bool
    confirmation_required: bool
    created_at: datetime


class WidgetConfigSchema(BaseModel):
    """Widget configuration."""
    primary_color: str
    secondary_color: str
    position: str
    avatar_url: Optional[str]
    bot_name: str
    greeting: str
    placeholder: str
    system_prompt: Optional[str]
    language: str
    enabled: bool
    show_sources: bool
    collect_feedback: bool


class WidgetConfigUpdateSchema(BaseModel):
    """Widget configuration update."""
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None
    position: Optional[str] = None
    avatar_url: Optional[str] = None
    bot_name: Optional[str] = None
    greeting: Optional[str] = None
    placeholder: Optional[str] = None
    system_prompt: Optional[str] = None
    language: Optional[str] = None
    enabled: Optional[bool] = None
    show_sources: Optional[bool] = None
    collect_feedback: Optional[bool] = None


class QueryAnalysisSchema(BaseModel):
    """Query analysis results."""
    query: str
    count: int
    avg_satisfaction: Optional[float]


class PaginatedResponse(BaseModel):
    """Paginated list response."""
    items: List
    total: int
    page: int
    page_size: int
    total_pages: int


# --- Helper Functions ---

async def get_tenant_by_id(tenant_id: str, db: AsyncSession) -> Tenant:
    """Get tenant or raise 404."""
    tenant = await db.get(Tenant, uuid.UUID(tenant_id))
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant


# --- Conversation Endpoints ---

@router.get("/conversations", response_model=PaginatedResponse)
async def list_conversations(
    tenant_id: str = Query(...),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    List all conversations for a tenant with pagination.
    """
    tenant_uuid = uuid.UUID(tenant_id)

    # Base query
    query = (
        select(Conversation)
        .options(selectinload(Conversation.session))
        .options(selectinload(Conversation.messages))
        .where(Conversation.tenant_id == tenant_uuid)
    )

    # Apply filters
    if status:
        query = query.where(Conversation.status == status)

    # Order by most recent
    query = query.order_by(desc(Conversation.started_at))

    # Get total count
    count_query = select(func.count(Conversation.id)).where(
        Conversation.tenant_id == tenant_uuid
    )
    if status:
        count_query = count_query.where(Conversation.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    conversations = result.scalars().all()

    items = []
    for conv in conversations:
        # Get last message
        last_msg = None
        msg_count = len(conv.messages)
        if conv.messages:
            last_message = sorted(conv.messages, key=lambda m: m.created_at)[-1]
            last_msg = last_message.content[:100] if last_message.content else None

        # Get visitor info from session
        visitor_email = None
        visitor_name = None
        if conv.session:
            visitor_email = conv.session.email
            visitor_name = conv.session.name

        items.append(ConversationListSchema(
            id=str(conv.id),
            session_id=str(conv.session_id),
            status=conv.status,
            started_at=conv.started_at,
            ended_at=conv.ended_at,
            message_count=msg_count,
            last_message=last_msg,
            visitor_email=visitor_email,
            visitor_name=visitor_name,
            resolution_type=conv.resolution_type,
            satisfaction_rating=conv.satisfaction_rating,
        ))

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailSchema)
async def get_conversation_detail(
    conversation_id: str,
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Get detailed conversation with all messages.
    """
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.session))
        .options(selectinload(Conversation.messages))
        .where(
            and_(
                Conversation.id == uuid.UUID(conversation_id),
                Conversation.tenant_id == uuid.UUID(tenant_id),
            )
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Build session info
    session_info = SessionSchema(
        id=str(conversation.session.id),
        fingerprint=conversation.session.fingerprint,
        user_id=conversation.session.user_id,
        email=conversation.session.email,
        name=conversation.session.name,
        created_at=conversation.session.created_at,
        last_seen_at=conversation.session.last_seen_at,
    )

    # Build messages list
    messages = []
    for msg in sorted(conversation.messages, key=lambda m: m.created_at):
        messages.append(MessageSchema(
            id=str(msg.id),
            role=msg.role,
            content=msg.content,
            sources=msg.sources or [],
            tool_calls=msg.tool_calls or [],
            latency_ms=msg.latency_ms,
            created_at=msg.created_at,
        ))

    return ConversationDetailSchema(
        id=str(conversation.id),
        session=session_info,
        status=conversation.status,
        started_at=conversation.started_at,
        ended_at=conversation.ended_at,
        resolution_type=conversation.resolution_type,
        satisfaction_rating=conversation.satisfaction_rating,
        messages=messages,
        metadata=conversation.metadata or {},
    )


@router.patch("/conversations/{conversation_id}")
async def update_conversation(
    conversation_id: str,
    tenant_id: str = Query(...),
    status: Optional[str] = None,
    resolution_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Update conversation status or resolution.
    """
    conversation = await db.get(Conversation, uuid.UUID(conversation_id))
    if not conversation or str(conversation.tenant_id) != tenant_id:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if status:
        conversation.status = status
        if status == "resolved":
            conversation.ended_at = datetime.utcnow()

    if resolution_type:
        conversation.resolution_type = resolution_type

    await db.commit()

    return {"status": "ok", "conversation_id": conversation_id}


# --- Leads Endpoints ---

@router.get("/leads", response_model=PaginatedResponse)
async def list_leads(
    tenant_id: str = Query(...),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    List all leads for a tenant.
    """
    tenant_uuid = uuid.UUID(tenant_id)

    query = select(Lead).where(Lead.tenant_id == tenant_uuid)

    if status:
        query = query.where(Lead.status == status)

    query = query.order_by(desc(Lead.created_at))

    # Get total
    count_query = select(func.count(Lead.id)).where(Lead.tenant_id == tenant_uuid)
    if status:
        count_query = count_query.where(Lead.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    leads = result.scalars().all()

    items = [
        LeadSchema(
            id=str(lead.id),
            email=lead.email,
            name=lead.name,
            company=lead.company,
            phone=lead.phone,
            message=lead.message,
            source=lead.source,
            page_url=lead.page_url,
            status=lead.status,
            created_at=lead.created_at,
        )
        for lead in leads
    ]

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch("/leads/{lead_id}")
async def update_lead(
    lead_id: str,
    tenant_id: str = Query(...),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Update lead status.
    """
    lead = await db.get(Lead, uuid.UUID(lead_id))
    if not lead or str(lead.tenant_id) != tenant_id:
        raise HTTPException(status_code=404, detail="Lead not found")

    if status:
        lead.status = status

    await db.commit()

    return {"status": "ok", "lead_id": lead_id}


# --- Handoff Tickets Endpoints ---

@router.get("/handoff-tickets", response_model=PaginatedResponse)
async def list_handoff_tickets(
    tenant_id: str = Query(...),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    List all handoff tickets for a tenant.
    """
    tenant_uuid = uuid.UUID(tenant_id)

    query = select(HandoffTicket).where(HandoffTicket.tenant_id == tenant_uuid)

    if status:
        query = query.where(HandoffTicket.status == status)

    query = query.order_by(desc(HandoffTicket.created_at))

    # Get total
    count_query = select(func.count(HandoffTicket.id)).where(
        HandoffTicket.tenant_id == tenant_uuid
    )
    if status:
        count_query = count_query.where(HandoffTicket.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    tickets = result.scalars().all()

    items = [
        HandoffTicketSchema(
            id=str(ticket.id),
            session_id=str(ticket.session_id) if ticket.session_id else None,
            conversation_id=str(ticket.conversation_id) if ticket.conversation_id else None,
            reason=ticket.reason,
            priority=ticket.priority,
            status=ticket.status,
            assigned_to=ticket.assigned_to,
            visitor_email=ticket.visitor_email,
            visitor_name=ticket.visitor_name,
            conversation_summary=ticket.conversation_summary,
            created_at=ticket.created_at,
            assigned_at=ticket.assigned_at,
            resolved_at=ticket.resolved_at,
        )
        for ticket in tickets
    ]

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch("/handoff-tickets/{ticket_id}")
async def update_handoff_ticket(
    ticket_id: str,
    tenant_id: str = Query(...),
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Update handoff ticket status or assignment.
    """
    ticket = await db.get(HandoffTicket, uuid.UUID(ticket_id))
    if not ticket or str(ticket.tenant_id) != tenant_id:
        raise HTTPException(status_code=404, detail="Ticket not found")

    if status:
        ticket.status = status
        if status == "assigned" and not ticket.assigned_at:
            ticket.assigned_at = datetime.utcnow()
        elif status == "resolved":
            ticket.resolved_at = datetime.utcnow()

    if assigned_to:
        ticket.assigned_to = assigned_to
        if not ticket.assigned_at:
            ticket.assigned_at = datetime.utcnow()

    await db.commit()

    return {"status": "ok", "ticket_id": ticket_id}


# --- Knowledge Sources Endpoints ---

@router.get("/knowledge-sources", response_model=List[KnowledgeSourceSchema])
async def list_knowledge_sources(
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    List all knowledge sources for a tenant.
    """
    result = await db.execute(
        select(KnowledgeSource)
        .where(KnowledgeSource.tenant_id == uuid.UUID(tenant_id))
        .order_by(desc(KnowledgeSource.created_at))
    )
    sources = result.scalars().all()

    return [
        KnowledgeSourceSchema(
            id=str(source.id),
            source_type=source.source_type,
            url=source.url,
            title=source.title,
            filename=source.filename,
            status=source.status,
            chunk_count=source.chunk_count or 0,
            last_indexed_at=source.last_indexed_at,
            created_at=source.created_at,
        )
        for source in sources
    ]


# --- Tools Endpoints ---

@router.get("/tools", response_model=List[ToolSchema])
async def list_tools(
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    List all tools for a tenant.
    """
    result = await db.execute(
        select(Tool)
        .where(Tool.tenant_id == uuid.UUID(tenant_id))
        .order_by(Tool.name)
    )
    tools = result.scalars().all()

    return [
        ToolSchema(
            id=str(tool.id),
            name=tool.name,
            description=tool.description,
            tool_type=tool.tool_type,
            enabled=tool.enabled,
            confirmation_required=tool.confirmation_required,
            created_at=tool.created_at,
        )
        for tool in tools
    ]


# --- Widget Config Endpoints ---

@router.get("/widget-config", response_model=WidgetConfigSchema)
async def get_widget_config(
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Get widget configuration for a tenant.
    """
    result = await db.execute(
        select(WidgetConfig).where(WidgetConfig.tenant_id == uuid.UUID(tenant_id))
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(status_code=404, detail="Widget config not found")

    return WidgetConfigSchema(
        primary_color=config.primary_color,
        secondary_color=config.secondary_color,
        position=config.position,
        avatar_url=config.avatar_url,
        bot_name=config.bot_name,
        greeting=config.greeting,
        placeholder=config.placeholder,
        system_prompt=config.system_prompt,
        language=config.language,
        enabled=config.enabled,
        show_sources=config.show_sources,
        collect_feedback=config.collect_feedback,
    )


@router.patch("/widget-config", response_model=WidgetConfigSchema)
async def update_widget_config(
    updates: WidgetConfigUpdateSchema,
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Update widget configuration.
    """
    result = await db.execute(
        select(WidgetConfig).where(WidgetConfig.tenant_id == uuid.UUID(tenant_id))
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(status_code=404, detail="Widget config not found")

    # Update only provided fields
    update_data = updates.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(config, field, value)

    await db.commit()
    await db.refresh(config)

    return WidgetConfigSchema(
        primary_color=config.primary_color,
        secondary_color=config.secondary_color,
        position=config.position,
        avatar_url=config.avatar_url,
        bot_name=config.bot_name,
        greeting=config.greeting,
        placeholder=config.placeholder,
        system_prompt=config.system_prompt,
        language=config.language,
        enabled=config.enabled,
        show_sources=config.show_sources,
        collect_feedback=config.collect_feedback,
    )


# --- Query Analysis Endpoints ---

@router.get("/query-analysis", response_model=dict)
async def get_query_analysis(
    tenant_id: str = Query(...),
    period: str = Query("30d", regex="^(7d|30d|90d)$"),
    db: AsyncSession = Depends(get_db),
):
    """
    Analyze user queries to find top queries and unanswered queries.
    """
    period_days = {"7d": 7, "30d": 30, "90d": 90}
    days = period_days[period]
    start_date = datetime.utcnow() - timedelta(days=days)
    tenant_uuid = uuid.UUID(tenant_id)

    # Get all user messages
    result = await db.execute(
        select(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            and_(
                Conversation.tenant_id == tenant_uuid,
                Message.role == "user",
                Message.created_at >= start_date,
            )
        )
    )
    messages = result.scalars().all()

    # Count query occurrences (simplified - in production use NLP for similarity)
    query_counts = Counter()
    for msg in messages:
        # Normalize query (lowercase, strip)
        normalized = msg.content.lower().strip()
        if len(normalized) > 5:  # Skip very short messages
            query_counts[normalized] += 1

    # Get top queries
    top_queries = [
        QueryAnalysisSchema(query=query, count=count, avg_satisfaction=None)
        for query, count in query_counts.most_common(10)
    ]

    # Find potentially unanswered queries
    # Check for responses that indicate no information found
    no_info_patterns = [
        "don't have that information",
        "couldn't find",
        "no information",
        "not sure",
        "unable to help",
    ]

    unanswered_result = await db.execute(
        select(Message.content)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            and_(
                Conversation.tenant_id == tenant_uuid,
                Message.role == "user",
                Message.created_at >= start_date,
            )
        )
    )

    # This is a simplified approach - in production, correlate with assistant responses
    unanswered_queries = []

    return {
        "top_queries": [q.model_dump() for q in top_queries],
        "unanswered_queries": unanswered_queries,
        "total_queries": len(messages),
        "unique_queries": len(query_counts),
    }


# --- Dashboard Overview ---

@router.get("/overview")
async def get_dashboard_overview(
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Get dashboard overview with key metrics.
    """
    tenant_uuid = uuid.UUID(tenant_id)
    today = datetime.utcnow().date()
    week_ago = today - timedelta(days=7)

    # Get counts
    conv_count = await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.tenant_id == tenant_uuid
        )
    )
    total_conversations = conv_count.scalar() or 0

    lead_count = await db.execute(
        select(func.count(Lead.id)).where(Lead.tenant_id == tenant_uuid)
    )
    total_leads = lead_count.scalar() or 0

    ticket_count = await db.execute(
        select(func.count(HandoffTicket.id)).where(
            and_(
                HandoffTicket.tenant_id == tenant_uuid,
                HandoffTicket.status == "pending",
            )
        )
    )
    pending_tickets = ticket_count.scalar() or 0

    source_count = await db.execute(
        select(func.count(KnowledgeSource.id)).where(
            KnowledgeSource.tenant_id == tenant_uuid
        )
    )
    total_sources = source_count.scalar() or 0

    # Get this week's conversations
    week_conv = await db.execute(
        select(func.count(Conversation.id)).where(
            and_(
                Conversation.tenant_id == tenant_uuid,
                Conversation.started_at >= datetime.combine(week_ago, datetime.min.time()),
            )
        )
    )
    week_conversations = week_conv.scalar() or 0

    # Get new leads this week
    week_leads = await db.execute(
        select(func.count(Lead.id)).where(
            and_(
                Lead.tenant_id == tenant_uuid,
                Lead.created_at >= datetime.combine(week_ago, datetime.min.time()),
            )
        )
    )
    new_leads_this_week = week_leads.scalar() or 0

    return {
        "total_conversations": total_conversations,
        "total_leads": total_leads,
        "pending_tickets": pending_tickets,
        "knowledge_sources": total_sources,
        "week_conversations": week_conversations,
        "new_leads_this_week": new_leads_this_week,
    }
