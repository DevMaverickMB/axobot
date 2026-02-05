"""
Tool Executor
Executes tools/actions with proper validation, database persistence, and integrations.
"""

from typing import Optional, Any
from dataclasses import dataclass
from datetime import datetime
import uuid

import httpx
import structlog

from src.core.config import settings


logger = structlog.get_logger()


@dataclass
class ToolResult:
    """Result of tool execution."""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None
    needs_confirmation: bool = False
    confirmation_message: Optional[str] = None
    user_message: Optional[str] = None  # Message to show to user


class ToolExecutor:
    """
    Executes tools defined for a tenant.
    Supports webhooks, native actions, and integrations.
    """

    def __init__(
        self,
        tenant_id: str,
        session_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
    ):
        self.tenant_id = tenant_id
        self.session_id = session_id
        self.conversation_id = conversation_id
        self._tools: dict = {}

    async def load_tools(self) -> None:
        """Load tools from database."""
        from src.core.database import async_session_maker
        from src.models.tool import Tool
        from sqlalchemy import select

        async with async_session_maker() as session:
            result = await session.execute(
                select(Tool).where(
                    Tool.tenant_id == uuid.UUID(self.tenant_id),
                    Tool.enabled == True,
                )
            )
            tools = result.scalars().all()

            self._tools = {tool.name: tool for tool in tools}

    async def execute(
        self,
        tool_name: str,
        parameters: dict,
        user_approved: bool = False,
        dry_run: bool = False,
    ) -> ToolResult:
        """
        Execute a tool with given parameters.

        Args:
            tool_name: Name of the tool to execute
            parameters: Tool parameters
            user_approved: Whether user has confirmed the action
            dry_run: If True, validate but don't execute

        Returns:
            ToolResult with success status and data/error
        """
        # Load tools if not already loaded
        if not self._tools:
            await self.load_tools()

        tool = self._tools.get(tool_name)
        if not tool:
            return ToolResult(
                success=False,
                error=f"Tool '{tool_name}' not found"
            )

        # Check confirmation
        if tool.confirmation_required and not user_approved:
            message = tool.confirmation_message or f"Execute {tool_name}?"
            # Replace placeholders in confirmation message
            for key, value in parameters.items():
                message = message.replace(f"{{{key}}}", str(value))

            return ToolResult(
                success=False,
                needs_confirmation=True,
                confirmation_message=message,
            )

        # Dry run - just validate
        if dry_run:
            return ToolResult(
                success=True,
                data={"validated": True, "parameters": parameters}
            )

        # Execute based on tool type
        try:
            match tool.tool_type:
                case "webhook":
                    return await self._execute_webhook(tool, parameters)
                case "native":
                    return await self._execute_native(tool, parameters)
                case "calendly":
                    return await self._execute_calendly(tool, parameters)
                case "hubspot":
                    return await self._execute_hubspot(tool, parameters)
                case "slack":
                    return await self._execute_slack(tool, parameters)
                case _:
                    return ToolResult(
                        success=False,
                        error=f"Unknown tool type: {tool.tool_type}"
                    )
        except Exception as e:
            logger.error(
                "Tool execution error",
                tool=tool_name,
                error=str(e),
            )
            return ToolResult(success=False, error=str(e))

    async def _execute_webhook(self, tool: Any, parameters: dict) -> ToolResult:
        """Execute a webhook tool."""
        config = tool.config
        url = config.get("url")
        method = config.get("method", "POST").upper()
        headers = config.get("headers", {})
        timeout = config.get("timeout", 30)

        if not url:
            return ToolResult(success=False, error="Webhook URL not configured")

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                json=parameters,
                timeout=timeout,
            )

            if response.is_success:
                try:
                    data = response.json()
                except Exception:
                    data = {"response": response.text}

                return ToolResult(
                    success=True,
                    data=data,
                    user_message=config.get("success_message", "Action completed successfully.")
                )
            else:
                return ToolResult(
                    success=False,
                    error=f"Webhook returned {response.status_code}: {response.text[:200]}"
                )

    async def _execute_native(self, tool: Any, parameters: dict) -> ToolResult:
        """Execute a native/built-in tool."""
        match tool.name:
            case "capture_lead":
                return await self._capture_lead(parameters)
            case "human_handoff":
                return await self._human_handoff(parameters)
            case _:
                return ToolResult(
                    success=False,
                    error=f"Unknown native tool: {tool.name}"
                )

    async def _capture_lead(self, parameters: dict) -> ToolResult:
        """
        Capture a lead and store in database.

        Parameters:
            email: Required - visitor's email
            name: Optional - visitor's name
            company: Optional - company name
            phone: Optional - phone number
            message: Optional - additional message
        """
        from src.core.database import async_session_maker
        from src.models.lead import Lead

        email = parameters.get("email")
        if not email:
            return ToolResult(
                success=False,
                error="Email is required to capture lead"
            )

        try:
            async with async_session_maker() as session:
                lead = Lead(
                    tenant_id=uuid.UUID(self.tenant_id),
                    session_id=uuid.UUID(self.session_id) if self.session_id else None,
                    conversation_id=uuid.UUID(self.conversation_id) if self.conversation_id else None,
                    email=email,
                    name=parameters.get("name"),
                    company=parameters.get("company"),
                    phone=parameters.get("phone"),
                    message=parameters.get("message"),
                    source="chatbot",
                    status="new",
                    extra_metadata={
                        "captured_at": datetime.utcnow().isoformat(),
                        "tool_parameters": parameters,
                    },
                )
                session.add(lead)
                await session.commit()

                logger.info(
                    "Lead captured",
                    lead_id=str(lead.id),
                    email=email,
                    tenant_id=self.tenant_id,
                )

                return ToolResult(
                    success=True,
                    data={
                        "lead_id": str(lead.id),
                        "email": email,
                        "name": parameters.get("name"),
                    },
                    user_message=f"Thank you{', ' + parameters.get('name') if parameters.get('name') else ''}! I've captured your information and our team will be in touch soon at {email}."
                )

        except Exception as e:
            logger.error("Failed to capture lead", error=str(e))
            return ToolResult(
                success=False,
                error=f"Failed to save lead: {str(e)}"
            )

    async def _human_handoff(self, parameters: dict) -> ToolResult:
        """
        Initiate handoff to human agent.
        Creates a ticket in the database and optionally notifies via Slack/external system.

        Parameters:
            reason: Optional - reason for handoff
            priority: Optional - low, medium, high, urgent
        """
        from src.core.database import async_session_maker
        from src.models.lead import HandoffTicket
        from src.models.conversation import Session, Conversation

        reason = parameters.get("reason", "User requested to speak with a human")
        priority = parameters.get("priority", "medium")

        try:
            async with async_session_maker() as session:
                # Get visitor info if available
                visitor_email = None
                visitor_name = None
                conversation_summary = None

                if self.session_id:
                    db_session = await session.get(Session, uuid.UUID(self.session_id))
                    if db_session:
                        visitor_email = db_session.email
                        visitor_name = db_session.name

                if self.conversation_id:
                    conversation = await session.get(Conversation, uuid.UUID(self.conversation_id))
                    if conversation:
                        # Get recent messages for context
                        from sqlalchemy import select
                        from src.models.conversation import Message

                        result = await session.execute(
                            select(Message)
                            .where(Message.conversation_id == uuid.UUID(self.conversation_id))
                            .order_by(Message.created_at.desc())
                            .limit(5)
                        )
                        messages = result.scalars().all()

                        if messages:
                            conversation_summary = "\n".join([
                                f"{m.role}: {m.content[:200]}" for m in reversed(messages)
                            ])

                ticket = HandoffTicket(
                    tenant_id=uuid.UUID(self.tenant_id),
                    session_id=uuid.UUID(self.session_id) if self.session_id else None,
                    conversation_id=uuid.UUID(self.conversation_id) if self.conversation_id else None,
                    reason=reason,
                    priority=priority,
                    status="pending",
                    visitor_email=visitor_email,
                    visitor_name=visitor_name,
                    conversation_summary=conversation_summary,
                    extra_metadata={
                        "created_at": datetime.utcnow().isoformat(),
                        "parameters": parameters,
                    },
                )
                session.add(ticket)

                # Update conversation status if exists
                if self.conversation_id:
                    conversation = await session.get(Conversation, uuid.UUID(self.conversation_id))
                    if conversation:
                        conversation.status = "handed_off"

                await session.commit()

                logger.info(
                    "Handoff ticket created",
                    ticket_id=str(ticket.id),
                    priority=priority,
                    tenant_id=self.tenant_id,
                )

                # Try to send Slack notification if configured
                await self._notify_handoff_slack(ticket, reason)

                return ToolResult(
                    success=True,
                    data={
                        "ticket_id": str(ticket.id),
                        "priority": priority,
                        "status": "pending",
                    },
                    user_message="I'm connecting you with a team member now. They'll be with you shortly. In the meantime, is there anything else I can help clarify?"
                )

        except Exception as e:
            logger.error("Failed to create handoff ticket", error=str(e))
            return ToolResult(
                success=False,
                error=f"Failed to initiate handoff: {str(e)}"
            )

    async def _notify_handoff_slack(self, ticket: Any, reason: str) -> None:
        """Send Slack notification for handoff (if configured)."""
        from src.core.database import async_session_maker
        from src.models.tenant import Tenant

        try:
            async with async_session_maker() as session:
                tenant = await session.get(Tenant, uuid.UUID(self.tenant_id))
                if not tenant:
                    return

                slack_webhook = tenant.settings.get("slack_webhook_url")
                if not slack_webhook:
                    return

                async with httpx.AsyncClient() as client:
                    await client.post(
                        slack_webhook,
                        json={
                            "text": f"🔔 New handoff request (Priority: {ticket.priority})",
                            "attachments": [
                                {
                                    "color": "#ff6b6b" if ticket.priority in ["high", "urgent"] else "#feca57",
                                    "fields": [
                                        {"title": "Reason", "value": reason, "short": False},
                                        {"title": "Visitor", "value": ticket.visitor_name or ticket.visitor_email or "Anonymous", "short": True},
                                        {"title": "Ticket ID", "value": str(ticket.id)[:8], "short": True},
                                    ],
                                }
                            ],
                        },
                        timeout=10,
                    )
        except Exception as e:
            logger.warning("Failed to send Slack notification", error=str(e))

    async def _execute_calendly(self, tool: Any, parameters: dict) -> ToolResult:
        """
        Execute Calendly booking - returns scheduling link.
        For actual booking, we'd use Calendly API, but returning the link is simpler
        and allows the user to pick their preferred time.

        Parameters:
            name: Required - visitor's name
            email: Required - visitor's email
            company: Optional - company name
            preferred_date: Optional - preferred date
        """
        config = tool.config
        calendly_url = config.get("calendly_url")  # e.g., https://calendly.com/yourcompany/demo
        api_key = config.get("api_key")

        name = parameters.get("name")
        email = parameters.get("email")

        if not name or not email:
            return ToolResult(
                success=False,
                error="Name and email are required to book a demo"
            )

        # Also capture as lead
        await self._capture_lead({
            "email": email,
            "name": name,
            "company": parameters.get("company"),
            "message": f"Requested demo booking. Preferred date: {parameters.get('preferred_date', 'Not specified')}",
        })

        if calendly_url:
            # Build URL with prefilled parameters
            booking_url = f"{calendly_url}?name={name}&email={email}"
            if parameters.get("company"):
                booking_url += f"&a1={parameters.get('company')}"

            return ToolResult(
                success=True,
                data={
                    "booking_url": booking_url,
                    "name": name,
                    "email": email,
                },
                user_message=f"I'd be happy to help you book a demo. Please use this link to choose a time that works best for you: {booking_url}"
            )
        else:
            # No Calendly configured - just capture the request
            return ToolResult(
                success=True,
                data={
                    "name": name,
                    "email": email,
                    "status": "request_captured",
                },
                user_message=f"Thanks {name}! I've noted your demo request. Our team will reach out to {email} shortly to schedule a time that works for you."
            )

    async def _execute_hubspot(self, tool: Any, parameters: dict) -> ToolResult:
        """
        Execute HubSpot action - create or update contact.

        Parameters:
            email: Required - contact email
            name: Optional - contact name
            company: Optional - company name
            properties: Optional - additional HubSpot properties
        """
        config = tool.config
        api_key = config.get("api_key")
        action = config.get("action", "create_contact")

        if not api_key:
            # Fallback to lead capture if HubSpot not configured
            return await self._capture_lead(parameters)

        email = parameters.get("email")
        if not email:
            return ToolResult(
                success=False,
                error="Email is required for HubSpot"
            )

        try:
            # Build contact properties
            properties = {
                "email": email,
            }
            if parameters.get("name"):
                # Split name into first/last
                name_parts = parameters["name"].split(" ", 1)
                properties["firstname"] = name_parts[0]
                if len(name_parts) > 1:
                    properties["lastname"] = name_parts[1]
            if parameters.get("company"):
                properties["company"] = parameters["company"]

            # Add any extra properties
            if parameters.get("properties"):
                properties.update(parameters["properties"])

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.hubapi.com/crm/v3/objects/contacts",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={"properties": properties},
                    timeout=30,
                )

                if response.status_code == 201:
                    data = response.json()
                    return ToolResult(
                        success=True,
                        data={
                            "hubspot_id": data.get("id"),
                            "email": email,
                        },
                        user_message=f"Thanks! I've saved your information and our team will be in touch soon."
                    )
                elif response.status_code == 409:
                    # Contact already exists - that's OK
                    return ToolResult(
                        success=True,
                        data={"email": email, "status": "already_exists"},
                        user_message=f"Thanks! We already have you in our system. Our team will follow up with you."
                    )
                else:
                    logger.error("HubSpot API error", status=response.status_code, body=response.text)
                    # Fallback to local lead capture
                    return await self._capture_lead(parameters)

        except Exception as e:
            logger.error("HubSpot integration error", error=str(e))
            # Fallback to local lead capture
            return await self._capture_lead(parameters)

    async def _execute_slack(self, tool: Any, parameters: dict) -> ToolResult:
        """
        Send Slack notification.

        Parameters:
            message: Required - message to send
            channel: Optional - channel override
        """
        config = tool.config
        webhook_url = config.get("webhook_url")
        channel = parameters.get("channel") or config.get("channel", "#general")

        if not webhook_url:
            return ToolResult(
                success=False,
                error="Slack webhook not configured"
            )

        message = parameters.get("message")
        if not message:
            return ToolResult(
                success=False,
                error="Message is required"
            )

        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook_url,
                json={
                    "channel": channel,
                    "text": message,
                    "attachments": parameters.get("attachments", []),
                },
                timeout=10,
            )

            if response.is_success:
                return ToolResult(
                    success=True,
                    data={"sent": True, "channel": channel},
                    user_message="I've notified the team."
                )
            else:
                return ToolResult(
                    success=False,
                    error=f"Slack error: {response.text}"
                )

    def get_tools_for_llm(self) -> list:
        """Get tool definitions in OpenAI function calling format."""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or f"Execute {tool.name}",
                    "parameters": tool.parameters_schema,
                }
            }
            for tool in self._tools.values()
        ]

    def get_tools_description(self) -> str:
        """Get human-readable description of available tools."""
        if not self._tools:
            return "No tools available."

        descriptions = []
        for tool in self._tools.values():
            params = tool.parameters_schema.get("properties", {})
            required = tool.parameters_schema.get("required", [])

            param_desc = []
            for param_name, param_info in params.items():
                req = "(required)" if param_name in required else "(optional)"
                param_desc.append(f"  - {param_name} {req}: {param_info.get('description', '')}")

            descriptions.append(
                f"- {tool.name}: {tool.description}\n" + "\n".join(param_desc)
            )

        return "\n".join(descriptions)
