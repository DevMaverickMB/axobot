"""
Script to add sample documents to the vector database for testing RAG functionality.
Usage: docker-compose exec backend python add_sample_docs.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.core.config import settings
from src.services.retriever import get_embedding_model, get_chroma_client
import uuid

# Sample documents about your AI assistant platform
SAMPLE_DOCS = [
    {
        "title": "AxoBot AI Assistant Platform Overview",
        "url": "https://example.com/docs/overview",
        "content": """
        AxoBot is an AI-powered customer support assistant platform. It provides intelligent,
        context-aware responses to customer queries using RAG (Retrieval Augmented Generation).
        The platform supports multi-tenant architecture, allowing multiple businesses to use
        the service with isolated data. Key features include real-time chat via WebSocket,
        web crawling for knowledge base creation, document uploads, and comprehensive analytics.
        """
    },
    {
        "title": "AxoBot Features and Capabilities",
        "url": "https://example.com/docs/features",
        "content": """
        AxoBot Features:
        - Real-time chat with streaming responses
        - Website crawling to automatically build knowledge base
        - Document upload support (PDF, DOCX, TXT, CSV, MD)
        - Multi-tenant data isolation
        - Analytics dashboard for tracking conversations
        - Customizable chat widget for embedding on websites
        - Support for multiple LLM providers (Gemini, OpenRouter)
        - Vector search using ChromaDB for accurate context retrieval
        - Conversation history and context management
        """
    },
    {
        "title": "Getting Started with AxoBot",
        "url": "https://example.com/docs/getting-started",
        "content": """
        To get started with AxoBot:
        1. Sign up for an account and create a tenant
        2. Add knowledge sources by crawling your website or uploading documents
        3. Customize the chat widget appearance and behavior
        4. Embed the widget code on your website
        5. Monitor conversations and analytics from the dashboard

        The platform uses Docker for easy deployment and includes PostgreSQL for data storage,
        Redis for caching, and ChromaDB for vector embeddings. It supports both Gemini and
        OpenRouter as LLM providers.
        """
    },
    {
        "title": "AxoBot Pricing and Plans",
        "url": "https://example.com/pricing",
        "content": """
        AxoBot offers flexible pricing plans:
        - Free Tier: Up to 100 conversations per month, 1 knowledge source
        - Starter: $29/month - 1,000 conversations, 10 knowledge sources
        - Professional: $99/month - 10,000 conversations, unlimited knowledge sources
        - Enterprise: Custom pricing with dedicated support and SLA

        All plans include real-time chat, analytics, and the embeddable widget.
        Enterprise plans can bring their own LLM API keys for cost optimization.
        """
    },
    {
        "title": "AxoBot Technical Architecture",
        "url": "https://example.com/docs/architecture",
        "content": """
        AxoBot Technical Stack:
        - Backend: FastAPI (Python) with async support
        - Database: PostgreSQL with asyncpg
        - Vector DB: ChromaDB for embeddings
        - Cache: Redis
        - Frontend Widget: React with TypeScript
        - LLM Integration: LangChain with support for multiple providers
        - State Management: LangGraph for conversation orchestration

        The system uses a retrieval-augmented generation (RAG) approach where user queries
        are first used to retrieve relevant documents from the vector database, then those
        documents are provided as context to the LLM for generating accurate responses.
        """
    },
]

def add_sample_documents(tenant_id: str):
    """Add sample documents to the vector database."""

    print(f"Adding sample documents for tenant: {tenant_id}")

    # Initialize embedder
    embedder = get_embedding_model()

    # Connect to ChromaDB
    client = get_chroma_client()

    # Get or create collection for tenant
    collection_name = f"{settings.CHROMA_COLLECTION_PREFIX}{tenant_id}"

    try:
        collection = client.get_collection(collection_name)
        print(f"Using existing collection: {collection_name}")
    except:
        collection = client.create_collection(
            name=collection_name,
            metadata={"tenant_id": tenant_id}
        )
        print(f"Created new collection: {collection_name}")

    # Add documents
    documents = []
    metadatas = []
    ids = []

    for i, doc in enumerate(SAMPLE_DOCS):
        doc_id = str(uuid.uuid4())

        documents.append(doc["content"].strip())
        metadatas.append({
            "title": doc["title"],
            "url": doc["url"],
            "source_type": "sample",
        })
        ids.append(doc_id)

        print(f"  [{i+1}/{len(SAMPLE_DOCS)}] {doc['title']}")

    # Generate embeddings and add to collection
    print("\nGenerating embeddings...")
    embeddings = embedder.encode(documents).tolist()

    collection.add(
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )

    print(f"\n✓ Added {len(SAMPLE_DOCS)} documents to collection")
    print(f"Total documents in collection: {collection.count()}")

    # Test retrieval
    print("\n--- Testing Retrieval ---")
    test_query = "What features does AxoBot have?"
    print(f"Query: {test_query}")

    query_embedding = embedder.encode(test_query).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3
    )

    print(f"\nTop 3 results:")
    for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
        print(f"{i+1}. {metadata['title']}")
        print(f"   {doc[:150]}...")
        print()

if __name__ == "__main__":
    # Test tenant ID
    TENANT_ID = "11111111-1111-1111-1111-111111111111"

    add_sample_documents(TENANT_ID)

    print("\n✓ Done! You can now ask questions about AxoBot features in the widget.")
