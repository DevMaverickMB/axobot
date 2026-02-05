"""
Conversation Orchestrator
Main AI pipeline using LangGraph for state management.
Supports true LLM streaming for real-time token delivery.
"""

from typing import AsyncGenerator, Optional, TypedDict, Literal
import uuid
import json
import re
from datetime import datetime
import asyncio

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
import structlog

from src.core.config import settings
from src.services.retriever import HybridRetriever
from src.services.tool_executor import ToolExecutor, ToolResult
from src.services.llm_provider import get_llm


logger = structlog.get_logger()


# --- State Definition ---

class ConversationState(TypedDict):
    """State for the conversation graph."""
    tenant_id: str
    session_id: str
    conversation_id: Optional[str]
    user_message: str
    rewritten_query: str
    intent: Literal["greeting", "knowledge", "action", "clarification", "unknown"]
    retrieved_docs: list
    relevance_score: float
    tool_calls: list
    tool_results: list
    response: str
    sources: list
    messages: list
    metadata: dict
    pending_confirmation: Optional[dict]
    # Flag to indicate streaming should be used for generation
    use_streaming: bool


# --- Graph Nodes ---

async def load_context(state: ConversationState) -> ConversationState:
    """Load conversation context from Redis."""
    from src.core.redis import conversation_cache

    # Try to load recent messages from cache
    cached = await conversation_cache.get(f"{state['conversation_id']}:messages")
    if cached:
        state["messages"] = json.loads(cached)
    else:
        state["messages"] = []

    return state


async def rewrite_query(state: ConversationState) -> ConversationState:
    """Rewrite query with conversation context for better retrieval."""
    if not state["messages"]:
        state["rewritten_query"] = state["user_message"]
        return state

    # Use LLM to rewrite query with context
    llm = get_llm(model_type="fast", temperature=0)

    context = "\n".join([
        f"{m['role']}: {m['content']}"
        for m in state["messages"][-4:]  # Last 4 messages
    ])

    prompt = f"""Given the conversation history, rewrite the user's latest message as a standalone query.

Conversation:
{context}

Latest message: {state['user_message']}

Rewritten query (standalone, specific):"""

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    state["rewritten_query"] = response.content.strip()

    logger.debug(
        "Query rewritten",
        original=state["user_message"],
        rewritten=state["rewritten_query"]
    )

    return state


async def classify_intent(state: ConversationState) -> ConversationState:
    """Classify the user's intent."""
    llm = get_llm(model_type="fast", temperature=0)

    # Check for action keywords
    action_keywords = [
        "book", "demo", "schedule", "meeting", "call",
        "contact", "email", "reach", "talk to", "speak",
        "human", "agent", "support", "help me with",
        "sign up", "register", "subscribe",
    ]

    message_lower = state["user_message"].lower()
    has_action_keyword = any(kw in message_lower for kw in action_keywords)

    prompt = f"""Classify the following user message into one of these categories:
- greeting: Simple greeting, thanks, or small talk
- knowledge: Question that requires searching the knowledge base for information
- action: Request to perform an action like booking a demo, contacting support, capturing contact info, or speaking with a human
- clarification: Ambiguous query that needs clarification
- unknown: Cannot determine

User message: {state['user_message']}

Consider:
- If the user wants to book something, contact someone, or provide their information, classify as "action"
- If the user asks "how", "what", "why", "when" questions about products/services, classify as "knowledge"
- If the user says hi, thanks, or similar, classify as "greeting"

Category (one word only):"""

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    intent = response.content.strip().lower()

    if intent not in ["greeting", "knowledge", "action", "clarification", "unknown"]:
        # Default based on keyword detection
        intent = "action" if has_action_keyword else "knowledge"

    state["intent"] = intent
    logger.debug("Intent classified", intent=intent)

    return state


def route_by_intent(state: ConversationState) -> str:
    """Route based on classified intent."""
    intent = state.get("intent", "knowledge")

    if intent == "greeting":
        return "direct_response"
    elif intent == "action":
        return "execute_tool"
    elif intent == "clarification":
        return "direct_response"
    else:
        return "retrieve_docs"


async def retrieve_docs(state: ConversationState) -> ConversationState:
    """Retrieve relevant documents from vector store."""
    retriever = HybridRetriever(state["tenant_id"])

    docs = await retriever.retrieve(
        query=state["rewritten_query"],
        top_k=settings.RAG_TOP_K,
    )

    state["retrieved_docs"] = docs
    logger.debug("Documents retrieved", count=len(docs))

    return state


async def grade_relevance(state: ConversationState) -> ConversationState:
    """Grade relevance of retrieved documents."""
    if not state["retrieved_docs"]:
        state["relevance_score"] = 0.0
        return state

    # Simple relevance check based on scores
    avg_score = sum(d.get("score", 0) for d in state["retrieved_docs"]) / len(state["retrieved_docs"])
    state["relevance_score"] = avg_score

    return state


def check_relevance(state: ConversationState) -> str:
    """Check if documents are relevant enough."""
    if state["relevance_score"] >= settings.RAG_MIN_RELEVANCE_SCORE:
        return "relevant"
    return "not_relevant"


async def prepare_rag_response(state: ConversationState) -> ConversationState:
    """
    Prepare for RAG response generation.
    Actual streaming generation happens outside the graph.
    """
    # Extract sources for later use
    state["sources"] = [
        {"title": doc.get("title"), "url": doc.get("url"), "snippet": doc.get("content", "")[:200]}
        for doc in state["retrieved_docs"][:3]
    ]

    # Mark that we need streaming generation
    state["use_streaming"] = True
    state["response"] = "__STREAM_RAG__"  # Placeholder indicating streaming needed

    return state


async def direct_response(state: ConversationState) -> ConversationState:
    """Generate direct response without RAG (for greetings, clarifications)."""
    # For direct responses, we also use streaming
    state["sources"] = []
    state["use_streaming"] = True
    state["response"] = "__STREAM_DIRECT__"  # Placeholder indicating streaming needed

    return state


async def execute_tool(state: ConversationState) -> ConversationState:
    """Execute a tool/action based on user intent."""
    llm = get_llm(model_type="fast", temperature=0)

    # Initialize tool executor
    executor = ToolExecutor(
        tenant_id=state["tenant_id"],
        session_id=state["session_id"],
        conversation_id=state["conversation_id"],
    )
    await executor.load_tools()

    # Get available tools
    tools_description = executor.get_tools_description()

    if tools_description == "No tools available.":
        # No tools configured - provide helpful response
        state["response"] = "I'd be happy to help you with that. Could you please provide your email address so our team can follow up with you?"
        state["sources"] = []
        state["use_streaming"] = False
        return state

    # Use LLM to determine which tool to use and extract parameters
    extract_prompt = f"""Based on the user's message, determine which tool to use and extract the required parameters.

Available tools:
{tools_description}

User message: {state['user_message']}

Conversation context:
{json.dumps(state.get('messages', [])[-4:], indent=2) if state.get('messages') else 'No previous messages'}

Respond in this exact JSON format:
{{
    "tool_name": "name of the tool to use",
    "parameters": {{
        "param1": "value1",
        "param2": "value2"
    }},
    "missing_info": ["list of required parameters that are missing from the conversation"]
}}

If you can't determine a specific tool, use "capture_lead" as default.
If important required parameters are missing, list them in missing_info.
Extract any information already provided in the conversation (like name, email, company).

JSON response:"""

    try:
        response = await llm.ainvoke([HumanMessage(content=extract_prompt)])
        response_text = response.content.strip()

        # Parse JSON from response (handle potential markdown code blocks)
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if json_match:
            tool_decision = json.loads(json_match.group())
        else:
            raise ValueError("No JSON found in response")

        tool_name = tool_decision.get("tool_name", "capture_lead")
        parameters = tool_decision.get("parameters", {})
        missing_info = tool_decision.get("missing_info", [])

        logger.info(
            "Tool decision",
            tool_name=tool_name,
            parameters=parameters,
            missing_info=missing_info,
        )

        # If critical info is missing, ask for it
        if missing_info and any(m in ["email", "name"] for m in missing_info):
            missing_str = " and ".join(missing_info)
            state["response"] = f"I'd be happy to help with that! Could you please provide your {missing_str}?"
            state["sources"] = []
            state["tool_calls"] = [{"tool": tool_name, "status": "awaiting_info", "missing": missing_info}]
            state["use_streaming"] = False
            return state

        # Execute the tool
        result = await executor.execute(
            tool_name=tool_name,
            parameters=parameters,
            user_approved=True,  # Auto-approve for now (confirmation handled separately)
        )

        state["tool_results"] = [{"tool": tool_name, "result": result.data, "success": result.success}]

        if result.needs_confirmation:
            state["response"] = result.confirmation_message
            state["pending_confirmation"] = {
                "tool": tool_name,
                "parameters": parameters,
            }
        elif result.success:
            state["response"] = result.user_message or "Done! Is there anything else I can help with?"
        else:
            state["response"] = f"I encountered an issue: {result.error}. Would you like to try again or speak with our team?"

        state["sources"] = []
        state["tool_calls"] = [{"tool": tool_name, "parameters": parameters, "success": result.success}]
        state["use_streaming"] = False

    except Exception as e:
        logger.error("Tool execution failed", error=str(e))
        state["response"] = "I'd be happy to help you with that. Could you please provide your email address so our team can follow up with you?"
        state["sources"] = []
        state["use_streaming"] = False

    return state


# --- Build Graph ---

def create_conversation_graph() -> StateGraph:
    """Create the conversation state machine."""
    graph = StateGraph(ConversationState)

    # Add nodes
    graph.add_node("load_context", load_context)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("retrieve_docs", retrieve_docs)
    graph.add_node("grade_relevance", grade_relevance)
    graph.add_node("prepare_rag_response", prepare_rag_response)
    graph.add_node("execute_tool", execute_tool)
    graph.add_node("direct_response", direct_response)

    # Define edges
    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "rewrite_query")
    graph.add_edge("rewrite_query", "classify_intent")

    # Conditional routing based on intent
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {
            "direct_response": "direct_response",
            "retrieve_docs": "retrieve_docs",
            "execute_tool": "execute_tool",
        }
    )

    graph.add_edge("retrieve_docs", "grade_relevance")
    graph.add_conditional_edges(
        "grade_relevance",
        check_relevance,
        {
            "relevant": "prepare_rag_response",
            "not_relevant": "direct_response"
        }
    )

    graph.add_edge("prepare_rag_response", END)
    graph.add_edge("execute_tool", END)
    graph.add_edge("direct_response", END)

    return graph.compile()


# --- Streaming Generation Functions ---

async def stream_rag_response(
    state: ConversationState,
) -> AsyncGenerator[str, None]:
    """
    Stream RAG response tokens directly from LLM.
    """
    llm = get_llm(model_type="pro", streaming=True)

    # Build context from retrieved docs
    context = "\n\n".join([
        f"Source: {doc.get('title', 'Unknown')} ({doc.get('url', '')})\n{doc.get('content', '')}"
        for doc in state["retrieved_docs"]
    ])

    system_prompt = """You are a helpful AI assistant. Answer the user's question based on the provided context.

RULES:
1. Only use information from the provided context
2. If the answer is not in the context, say "I don't have that information"
3. Be concise and helpful
4. Cite sources using [Source Title](url) format when referencing specific information

CONTEXT:
{context}
""".format(context=context)

    messages = [
        SystemMessage(content=system_prompt),
        *[
            HumanMessage(content=m["content"]) if m["role"] == "user"
            else AIMessage(content=m["content"])
            for m in state.get("messages", [])[-6:]
        ],
        HumanMessage(content=state["user_message"]),
    ]

    # Use astream for true streaming
    async for chunk in llm.astream(messages):
        if hasattr(chunk, 'content') and chunk.content:
            yield chunk.content


async def stream_direct_response(
    state: ConversationState,
) -> AsyncGenerator[str, None]:
    """
    Stream direct response tokens (greetings, clarifications, fallbacks).
    """
    llm = get_llm(model_type="fast", streaming=True, temperature=0.7)

    intent = state.get("intent", "unknown")

    if intent == "greeting":
        prompt = "Respond to this greeting in a friendly, professional manner: " + state["user_message"]
    elif intent == "clarification":
        prompt = "The user's question is unclear. Politely ask for clarification: " + state["user_message"]
    else:
        prompt = "I couldn't find relevant information in my knowledge base. Apologize and offer to help differently: " + state["user_message"]

    # Use astream for true streaming
    async for chunk in llm.astream([HumanMessage(content=prompt)]):
        if hasattr(chunk, 'content') and chunk.content:
            yield chunk.content


# --- Message Persistence ---

async def persist_messages(
    tenant_id: str,
    session_id: str,
    conversation_id: str,
    user_message: str,
    assistant_response: str,
    sources: list,
    tool_calls: list,
    latency_ms: int,
) -> None:
    """Persist messages to database."""
    from src.core.database import async_session_maker
    from src.models.conversation import Conversation, Message
    from sqlalchemy import select

    try:
        async with async_session_maker() as session:
            # Get or create conversation
            result = await session.execute(
                select(Conversation).where(Conversation.id == uuid.UUID(conversation_id))
            )
            conversation = result.scalar_one_or_none()

            if not conversation:
                conversation = Conversation(
                    id=uuid.UUID(conversation_id),
                    tenant_id=uuid.UUID(tenant_id),
                    session_id=uuid.UUID(session_id),
                    status="active",
                )
                session.add(conversation)
                await session.flush()

            # Save user message
            user_msg = Message(
                conversation_id=conversation.id,
                role="user",
                content=user_message,
                sources=[],
                tool_calls=[],
            )
            session.add(user_msg)

            # Save assistant message
            assistant_msg = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=assistant_response,
                sources=sources,
                tool_calls=tool_calls,
                latency_ms=latency_ms,
            )
            session.add(assistant_msg)

            await session.commit()

            logger.debug(
                "Messages persisted",
                conversation_id=conversation_id,
                latency_ms=latency_ms,
            )

    except Exception as e:
        logger.error("Failed to persist messages", error=str(e))


# --- Main Entry Point ---

async def process_message(
    tenant_id: str,
    session_id: str,
    conversation_id: Optional[str],
    user_message: str,
    metadata: dict = None,
) -> AsyncGenerator[dict, None]:
    """
    Process a user message and yield streaming events.

    Events:
    - {"type": "typing", "payload": {"status": "..."}}
    - {"type": "token", "payload": {"content": "..."}}
    - {"type": "tool_status", "payload": {"tool_name": "...", "status": "..."}}
    - {"type": "message_complete", "payload": {"message_id": "...", "sources": [...]}}
    """
    import time
    start_time = time.time()

    # Create or use conversation ID
    if not conversation_id:
        conversation_id = str(uuid.uuid4())

    # Initial state
    state: ConversationState = {
        "tenant_id": tenant_id,
        "session_id": session_id,
        "conversation_id": conversation_id,
        "user_message": user_message,
        "rewritten_query": "",
        "intent": "unknown",
        "retrieved_docs": [],
        "relevance_score": 0.0,
        "tool_calls": [],
        "tool_results": [],
        "response": "",
        "sources": [],
        "messages": [],
        "metadata": metadata or {},
        "pending_confirmation": None,
        "use_streaming": False,
    }

    try:
        # Yield status update
        yield {"type": "typing", "payload": {"status": "thinking"}}

        # Run the graph (routing and preparation)
        graph = create_conversation_graph()
        result = await graph.ainvoke(state)

        # Yield tool status if tools were used
        if result.get("tool_calls"):
            for tool_call in result["tool_calls"]:
                yield {
                    "type": "tool_status",
                    "payload": {
                        "tool_name": tool_call.get("tool"),
                        "status": "completed" if tool_call.get("success") else "failed",
                    }
                }

        # Handle streaming or non-streaming response
        full_response = ""

        if result.get("use_streaming"):
            # True LLM streaming
            yield {"type": "typing", "payload": {"status": "generating"}}

            if result.get("response") == "__STREAM_RAG__":
                # Stream RAG response
                async for token in stream_rag_response(result):
                    full_response += token
                    yield {"type": "token", "payload": {"content": token}}
            elif result.get("response") == "__STREAM_DIRECT__":
                # Stream direct response
                async for token in stream_direct_response(result):
                    full_response += token
                    yield {"type": "token", "payload": {"content": token}}
        else:
            # Non-streaming response (e.g., tool execution results)
            full_response = result.get("response", "")
            # Yield tokens with small delay for smooth display
            words = full_response.split()
            for i, word in enumerate(words):
                token = word + (" " if i < len(words) - 1 else "")
                yield {"type": "token", "payload": {"content": token}}
                await asyncio.sleep(0.02)  # Small delay for smoother display

        # Calculate latency
        latency_ms = int((time.time() - start_time) * 1000)

        # Generate message ID
        message_id = str(uuid.uuid4())

        # Persist to database
        await persist_messages(
            tenant_id=tenant_id,
            session_id=session_id,
            conversation_id=conversation_id,
            user_message=user_message,
            assistant_response=full_response,
            sources=result.get("sources", []),
            tool_calls=result.get("tool_calls", []),
            latency_ms=latency_ms,
        )

        # Save to cache
        from src.core.redis import conversation_cache

        messages = result.get("messages", [])
        messages.append({"role": "user", "content": user_message})
        messages.append({"role": "assistant", "content": full_response})
        await conversation_cache.set(
            f"{conversation_id}:messages",
            json.dumps(messages[-20:]),  # Keep last 20 messages
            ttl=3600,
        )

        # Yield completion
        yield {
            "type": "message_complete",
            "payload": {
                "message_id": message_id,
                "conversation_id": conversation_id,
                "sources": result.get("sources", []),
                "latency_ms": latency_ms,
                "tool_calls": result.get("tool_calls", []),
            }
        }

    except Exception as e:
        logger.error("Error processing message", error=str(e))
        yield {
            "type": "error",
            "payload": {
                "error_code": "processing_error",
                "message": "Sorry, I encountered an error. Please try again."
            }
        }
