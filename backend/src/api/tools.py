"""
Tools & Actions Endpoints
Manages custom tools and integrations for tenants.
"""

from typing import Optional, List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from src.core.database import get_db
from src.models.tool import Tool


router = APIRouter()
logger = structlog.get_logger()


# --- Schemas ---

class ToolParameterSchema(BaseModel):
    """JSON Schema for tool parameters."""
    type: str = "object"
    properties: dict
    required: Optional[List[str]] = None


class ToolCreateRequest(BaseModel):
    """Request to create a new tool."""
    name: str
    description: Optional[str] = None
    tool_type: str  # native, webhook, calendly, hubspot, slack
    parameters_schema: ToolParameterSchema
    config: dict = {}
    confirmation_required: bool = False
    confirmation_message: Optional[str] = None


class ToolUpdateRequest(BaseModel):
    """Request to update a tool."""
    name: Optional[str] = None
    description: Optional[str] = None
    parameters_schema: Optional[ToolParameterSchema] = None
    config: Optional[dict] = None
    confirmation_required: Optional[bool] = None
    confirmation_message: Optional[str] = None
    enabled: Optional[bool] = None


class ToolResponse(BaseModel):
    """Tool response."""
    id: str
    name: str
    description: Optional[str]
    tool_type: str
    parameters_schema: dict
    confirmation_required: bool
    enabled: bool


class ToolTestRequest(BaseModel):
    """Request to test a tool execution."""
    parameters: dict


class ToolTestResponse(BaseModel):
    """Tool test execution result."""
    success: bool
    result: Optional[dict] = None
    error: Optional[str] = None


# --- Built-in Tool Templates ---

BUILT_IN_TOOLS = {
    "capture_lead": {
        "name": "capture_lead",
        "description": "Capture visitor information as a lead",
        "tool_type": "native",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Visitor's name"},
                "email": {"type": "string", "description": "Visitor's email"},
                "company": {"type": "string", "description": "Company name"},
                "message": {"type": "string", "description": "Additional message"},
            },
            "required": ["email"],
        },
        "confirmation_required": False,
    },
    "book_demo": {
        "name": "book_demo",
        "description": "Book a product demo with the sales team",
        "tool_type": "calendly",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Full name"},
                "email": {"type": "string", "description": "Email address"},
                "company": {"type": "string", "description": "Company name"},
                "preferred_date": {"type": "string", "description": "Preferred date (YYYY-MM-DD)"},
            },
            "required": ["name", "email"],
        },
        "confirmation_required": True,
        "confirmation_message": "I'll book a demo for {name}. Should I proceed?",
    },
    "human_handoff": {
        "name": "human_handoff",
        "description": "Transfer conversation to a human agent",
        "tool_type": "native",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "reason": {"type": "string", "description": "Reason for handoff"},
                "priority": {"type": "string", "enum": ["low", "medium", "high"]},
            },
        },
        "confirmation_required": True,
        "confirmation_message": "Would you like me to connect you with a human agent?",
    },
}


# --- Endpoints ---

@router.get("", response_model=List[ToolResponse])
async def list_tools(
    tenant_id: str = Query(...),
    enabled_only: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """
    List all tools for a tenant.
    """
    query = select(Tool).where(Tool.tenant_id == uuid.UUID(tenant_id))

    if enabled_only:
        query = query.where(Tool.enabled == True)

    result = await db.execute(query)
    tools = result.scalars().all()

    return [
        ToolResponse(
            id=str(t.id),
            name=t.name,
            description=t.description,
            tool_type=t.tool_type,
            parameters_schema=t.parameters_schema,
            confirmation_required=t.confirmation_required,
            enabled=t.enabled,
        )
        for t in tools
    ]


@router.post("", response_model=ToolResponse, status_code=201)
async def create_tool(
    request: ToolCreateRequest,
    tenant_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new custom tool.
    """
    tool = Tool(
        tenant_id=uuid.UUID(tenant_id),
        name=request.name,
        description=request.description,
        tool_type=request.tool_type,
        parameters_schema=request.parameters_schema.model_dump(),
        config=request.config,
        confirmation_required=request.confirmation_required,
        confirmation_message=request.confirmation_message,
    )
    db.add(tool)
    await db.flush()

    logger.info("Tool created", tool_id=str(tool.id), name=tool.name)

    return ToolResponse(
        id=str(tool.id),
        name=tool.name,
        description=tool.description,
        tool_type=tool.tool_type,
        parameters_schema=tool.parameters_schema,
        confirmation_required=tool.confirmation_required,
        enabled=tool.enabled,
    )


@router.get("/templates")
async def get_tool_templates():
    """
    Get built-in tool templates that can be customized.
    """
    return BUILT_IN_TOOLS


@router.post("/from-template", response_model=ToolResponse, status_code=201)
async def create_from_template(
    template_name: str = Query(...),
    tenant_id: str = Query(...),
    config: Optional[dict] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a tool from a built-in template.
    """
    if template_name not in BUILT_IN_TOOLS:
        raise HTTPException(status_code=404, detail="Template not found")

    template = BUILT_IN_TOOLS[template_name]

    tool = Tool(
        tenant_id=uuid.UUID(tenant_id),
        name=template["name"],
        description=template["description"],
        tool_type=template["tool_type"],
        parameters_schema=template["parameters_schema"],
        config=config or {},
        confirmation_required=template.get("confirmation_required", False),
        confirmation_message=template.get("confirmation_message"),
    )
    db.add(tool)
    await db.flush()

    return ToolResponse(
        id=str(tool.id),
        name=tool.name,
        description=tool.description,
        tool_type=tool.tool_type,
        parameters_schema=tool.parameters_schema,
        confirmation_required=tool.confirmation_required,
        enabled=tool.enabled,
    )


@router.get("/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific tool.
    """
    tool = await db.get(Tool, uuid.UUID(tool_id))
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")

    return ToolResponse(
        id=str(tool.id),
        name=tool.name,
        description=tool.description,
        tool_type=tool.tool_type,
        parameters_schema=tool.parameters_schema,
        confirmation_required=tool.confirmation_required,
        enabled=tool.enabled,
    )


@router.put("/{tool_id}", response_model=ToolResponse)
async def update_tool(
    tool_id: str,
    request: ToolUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Update a tool.
    """
    tool = await db.get(Tool, uuid.UUID(tool_id))
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")

    if request.name is not None:
        tool.name = request.name
    if request.description is not None:
        tool.description = request.description
    if request.parameters_schema is not None:
        tool.parameters_schema = request.parameters_schema.model_dump()
    if request.config is not None:
        tool.config = request.config
    if request.confirmation_required is not None:
        tool.confirmation_required = request.confirmation_required
    if request.confirmation_message is not None:
        tool.confirmation_message = request.confirmation_message
    if request.enabled is not None:
        tool.enabled = request.enabled

    await db.flush()

    return ToolResponse(
        id=str(tool.id),
        name=tool.name,
        description=tool.description,
        tool_type=tool.tool_type,
        parameters_schema=tool.parameters_schema,
        confirmation_required=tool.confirmation_required,
        enabled=tool.enabled,
    )


@router.delete("/{tool_id}")
async def delete_tool(
    tool_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a tool.
    """
    tool = await db.get(Tool, uuid.UUID(tool_id))
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")

    await db.delete(tool)
    await db.flush()

    return {"status": "deleted", "tool_id": tool_id}


@router.post("/{tool_id}/test", response_model=ToolTestResponse)
async def test_tool(
    tool_id: str,
    request: ToolTestRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Test a tool execution with sample parameters.
    """
    tool = await db.get(Tool, uuid.UUID(tool_id))
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")

    from src.services.tool_executor import ToolExecutor

    executor = ToolExecutor(str(tool.tenant_id))
    result = await executor.execute(
        tool_name=tool.name,
        parameters=request.parameters,
        user_approved=True,  # Skip confirmation for testing
        dry_run=True,
    )

    return ToolTestResponse(
        success=result.success,
        result=result.data,
        error=result.error,
    )
