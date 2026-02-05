"""
Chat Endpoints
Handles WebSocket connections and REST fallback for chat.
"""

from datetime import datetime
from typing import Optional, List
import uuid
import json

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from src.core.config import settings
from src.core.database import get_db
from src.core.redis import conversation_cache, get_redis
from src.models.conversation import Session, Conversation, Message, Feedback
from src.api.auth import verify_session_token


router = APIRouter()
logger = structlog.get_logger()


# --- Schemas ---

class MessageRequest(BaseModel):
    """Request to send a message."""
    conversation_id: Optional[str] = None
    content: str
    metadata: Optional[dict] = None


class SourceSchema(BaseModel):
    """Source citation in response."""
    title: str
    url: str
    snippet: Optional[str] = None


class MessageResponse(BaseModel):
    """Chat message response."""
    message_id: str
    content: str
    sources: List[SourceSchema]
    conversation_id: str


class ConversationSchema(BaseModel):
    """Conversation summary."""
    id: str
    status: str
    started_at: datetime
    ended_at: Optional[datetime]
    message_count: int


class ConversationDetailSchema(BaseModel):
    """Conversation with messages."""
    id: str
    status: str
    started_at: datetime
    messages: List[dict]


class FeedbackRequest(BaseModel):
    """Feedback submission."""
    conversation_id: str
    message_id: Optional[str] = None
    rating: str  # positive, negative
    comment: Optional[str] = None


# --- WebSocket Manager ---

class ConnectionManager:
    """Manages WebSocket connections per tenant."""

    def __init__(self):
        self.active_connections: dict[str, dict[str, WebSocket]] = {}
        self.cancellation_flags: dict[str, bool] = {}  # Track cancellation requests

    async def connect(self, websocket: WebSocket, tenant_id: str, session_id: str):
        await websocket.accept()
        if tenant_id not in self.active_connections:
            self.active_connections[tenant_id] = {}
        self.active_connections[tenant_id][session_id] = websocket
        self.cancellation_flags[session_id] = False

    def disconnect(self, tenant_id: str, session_id: str):
        if tenant_id in self.active_connections:
            self.active_connections[tenant_id].pop(session_id, None)
        self.cancellation_flags.pop(session_id, None)

    async def send_message(self, tenant_id: str, session_id: str, message: dict):
        if tenant_id in self.active_connections:
            ws = self.active_connections[tenant_id].get(session_id)
            if ws:
                await ws.send_json(message)

    def request_cancellation(self, session_id: str):
        """Request cancellation of ongoing generation for a session."""
        self.cancellation_flags[session_id] = True

    def is_cancelled(self, session_id: str) -> bool:
        """Check if generation should be cancelled for a session."""
        return self.cancellation_flags.get(session_id, False)

    def reset_cancellation(self, session_id: str):
        """Reset cancellation flag after generation completes."""
        self.cancellation_flags[session_id] = False


manager = ConnectionManager()


# --- WebSocket Endpoint ---

@router.websocket("/ws")
async def websocket_chat(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    WebSocket endpoint for real-time chat.

    Protocol:
    - Client sends: {"type": "user_message", "payload": {"content": "...", "conversation_id": "..."}}
    - Server sends: {"type": "token", "payload": {"content": "..."}}
    - Server sends: {"type": "message_complete", "payload": {"message_id": "...", "sources": [...]}}
    """
    # Verify token
    try:
        payload = verify_session_token(token)
        session_id = payload["session_id"]
        tenant_id = payload["tenant_id"]
    except HTTPException:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await manager.connect(websocket, tenant_id, session_id)
    logger.info("WebSocket connected", session_id=session_id, tenant_id=tenant_id)

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            logger.info("WebSocket received message", msg_type=msg_type, session_id=session_id)

            if msg_type == "user_message":
                await handle_user_message(
                    websocket,
                    tenant_id,
                    session_id,
                    data.get("payload", {}),
                )
            elif msg_type == "stop_generation":
                # Request cancellation of ongoing generation
                manager.request_cancellation(session_id)
                logger.info("Generation cancellation requested", session_id=session_id)
                await websocket.send_json({
                    "type": "generation_cancelled",
                    "payload": {"message": "Generation stopped by user"}
                })
            elif msg_type == "typing_indicator":
                # Acknowledge typing
                pass

    except WebSocketDisconnect:
        manager.disconnect(tenant_id, session_id)
        logger.info("WebSocket disconnected", session_id=session_id)
    except Exception as e:
        import traceback
        logger.error("WebSocket error", error=str(e), traceback=traceback.format_exc(), session_id=session_id)
        manager.disconnect(tenant_id, session_id)


async def handle_user_message(
    websocket: WebSocket,
    tenant_id: str,
    session_id: str,
    payload: dict,
):
    """Process a user message and stream the response."""
    from src.services.orchestrator import process_message
    import traceback

    content = payload.get("content", "").strip()
    conversation_id = payload.get("conversation_id")

    logger.info("Processing user message", content=content[:50], tenant_id=tenant_id, session_id=session_id)

    if not content:
        await websocket.send_json({
            "type": "error",
            "payload": {"error_code": "empty_message", "message": "Message cannot be empty"}
        })
        return

    try:
        # Reset cancellation flag before starting
        manager.reset_cancellation(session_id)

        # Send typing indicator
        await websocket.send_json({"type": "typing", "payload": {"status": "thinking"}})

        # Process message through orchestrator
        async for event in process_message(
            tenant_id=tenant_id,
            session_id=session_id,
            conversation_id=conversation_id,
            user_message=content,
            metadata=payload.get("metadata", {}),
        ):
            # Check for cancellation
            if manager.is_cancelled(session_id):
                logger.info("Generation cancelled mid-stream", session_id=session_id)
                await websocket.send_json({
                    "type": "generation_cancelled",
                    "payload": {"message": "Generation stopped by user"}
                })
                break

            await websocket.send_json(event)

    except Exception as e:
        logger.error("Error processing message", error=str(e), traceback=traceback.format_exc())
        await websocket.send_json({
            "type": "error",
            "payload": {"error_code": "processing_error", "message": "Failed to process message"}
        })
    finally:
        # Reset cancellation flag after processing
        manager.reset_cancellation(session_id)


# --- REST Endpoints (Fallback) ---

@router.post("/message", response_model=MessageResponse)
async def send_message(
    request: MessageRequest,
    token: str = Query(..., description="Session JWT token"),
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get a response (non-streaming fallback).
    For environments that don't support WebSocket (e.g., some proxies, older browsers).
    """
    from src.services.orchestrator import process_message
    import traceback

    # Verify token
    try:
        payload = verify_session_token(token)
        session_id = payload["session_id"]
        tenant_id = payload["tenant_id"]
    except HTTPException as e:
        raise HTTPException(status_code=401, detail="Invalid token")

    logger.info("REST message request", content=request.content[:50], tenant_id=tenant_id, session_id=session_id)

    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    try:
        # Collect all events from the streaming orchestrator
        full_content = ""
        sources = []
        message_id = None
        conversation_id_result = request.conversation_id

        async for event in process_message(
            tenant_id=tenant_id,
            session_id=session_id,
            conversation_id=request.conversation_id,
            user_message=request.content,
            metadata=request.metadata or {},
        ):
            event_type = event.get("type")
            payload = event.get("payload", {})

            if event_type == "token":
                # Accumulate tokens
                full_content += payload.get("content", "")
            elif event_type == "message_complete":
                # Final event with metadata
                message_id = payload.get("message_id")
                sources = payload.get("sources", [])
                conversation_id_result = payload.get("conversation_id", conversation_id_result)
            elif event_type == "error":
                raise HTTPException(status_code=500, detail=payload.get("message", "Processing error"))

        if not message_id:
            raise HTTPException(status_code=500, detail="Failed to generate response")

        return MessageResponse(
            message_id=message_id,
            content=full_content,
            sources=[SourceSchema(**src) for src in sources],
            conversation_id=conversation_id_result,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in REST message endpoint", error=str(e), traceback=traceback.format_exc())
        raise HTTPException(status_code=500, detail="Failed to process message")


@router.get("/conversations", response_model=List[ConversationSchema])
async def list_conversations(
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    # session: Session = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """
    List conversations for the current session.
    """
    # TODO: Implement with proper auth
    return []


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailSchema)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific conversation with all messages.
    """
    conversation = await db.get(Conversation, uuid.UUID(conversation_id))
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = []
    for msg in conversation.messages:
        messages.append({
            "id": str(msg.id),
            "role": msg.role,
            "content": msg.content,
            "sources": msg.sources,
            "created_at": msg.created_at.isoformat(),
        })

    return ConversationDetailSchema(
        id=str(conversation.id),
        status=conversation.status,
        started_at=conversation.started_at,
        messages=messages,
    )


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Submit feedback for a message or conversation.
    """
    feedback = Feedback(
        conversation_id=uuid.UUID(request.conversation_id),
        message_id=uuid.UUID(request.message_id) if request.message_id else None,
        rating=request.rating,
        comment=request.comment,
    )
    db.add(feedback)
    await db.flush()

    return {"status": "ok", "feedback_id": str(feedback.id)}
