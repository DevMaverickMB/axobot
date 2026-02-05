"""
Document Processing Tasks
Celery tasks for document upload processing and indexing.
"""

import asyncio
import base64
from datetime import datetime
from typing import Optional, List
import uuid
import re

from celery import shared_task
import structlog
import httpx
import trafilatura

from src.core.config import settings

logger = structlog.get_logger()


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def chunk_text(text: str, chunk_size: int = None, chunk_overlap: int = None) -> List[dict]:
    """
    Split text into overlapping chunks.

    Uses a simple recursive approach:
    1. Split by paragraphs first
    2. If paragraphs are too long, split by sentences
    3. If sentences are too long, split by characters

    Args:
        text: Text to chunk
        chunk_size: Maximum chunk size (default from settings)
        chunk_overlap: Overlap between chunks (default from settings)

    Returns:
        List of {"content": str, "chunk_index": int} dicts
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    if not text or not text.strip():
        return []

    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()

    chunks = []
    current_chunk = ""
    chunk_index = 0

    # Split by paragraphs (double newlines in original, now single spaces after normalization)
    # Try to split by sentences instead
    sentences = re.split(r'(?<=[.!?])\s+', text)

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # If adding this sentence exceeds chunk_size, save current chunk and start new one
        if len(current_chunk) + len(sentence) + 1 > chunk_size:
            if current_chunk:
                chunks.append({
                    "content": current_chunk.strip(),
                    "chunk_index": chunk_index,
                })
                chunk_index += 1

                # Keep overlap from end of current chunk
                if chunk_overlap > 0:
                    overlap_text = current_chunk[-chunk_overlap:] if len(current_chunk) > chunk_overlap else current_chunk
                    current_chunk = overlap_text + " " + sentence
                else:
                    current_chunk = sentence
            else:
                # Sentence itself is too long, force split
                while len(sentence) > chunk_size:
                    chunks.append({
                        "content": sentence[:chunk_size].strip(),
                        "chunk_index": chunk_index,
                    })
                    chunk_index += 1
                    sentence = sentence[chunk_size - chunk_overlap:]
                current_chunk = sentence
        else:
            current_chunk = (current_chunk + " " + sentence).strip() if current_chunk else sentence

    # Don't forget the last chunk
    if current_chunk.strip():
        chunks.append({
            "content": current_chunk.strip(),
            "chunk_index": chunk_index,
        })

    return chunks


def extract_text_from_file(content: bytes, file_type: str) -> str:
    """
    Extract text from file content based on file type.

    Args:
        content: Raw file bytes
        file_type: File type (pdf, docx, txt, csv, markdown)

    Returns:
        Extracted text content
    """
    if file_type in ("txt", "markdown"):
        return content.decode("utf-8", errors="ignore")

    if file_type == "csv":
        # For CSV, convert to readable format
        import csv
        import io
        text_content = content.decode("utf-8", errors="ignore")
        reader = csv.reader(io.StringIO(text_content))
        rows = []
        for row in reader:
            rows.append(" | ".join(row))
        return "\n".join(rows)

    if file_type == "pdf":
        try:
            import pypdf
            import io
            reader = pypdf.PdfReader(io.BytesIO(content))
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.warning("PDF extraction failed, trying alternative", error=str(e))
            # Fallback: try pdfplumber if available
            try:
                import pdfplumber
                import io
                with pdfplumber.open(io.BytesIO(content)) as pdf:
                    text_parts = []
                    for page in pdf.pages:
                        text = page.extract_text()
                        if text:
                            text_parts.append(text)
                    return "\n\n".join(text_parts)
            except ImportError:
                raise ValueError("No PDF library available (pypdf or pdfplumber)")

    if file_type == "docx":
        try:
            import docx
            import io
            doc = docx.Document(io.BytesIO(content))
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n\n".join(paragraphs)
        except Exception as e:
            raise ValueError(f"DOCX extraction failed: {str(e)}")

    raise ValueError(f"Unsupported file type: {file_type}")


async def fetch_webpage_content(url: str) -> Optional[str]:
    """
    Fetch and extract content from a webpage URL.

    Args:
        url: URL to fetch

    Returns:
        Extracted text content or None
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                url,
                headers={"User-Agent": "AxoBot Indexer/1.0"},
                follow_redirects=True,
            )
            response.raise_for_status()
            html = response.text

        # Extract content using trafilatura
        content = trafilatura.extract(
            html,
            include_links=False,
            include_tables=True,
            include_images=False,
            include_formatting=True,
            output_format="markdown",
        )

        return content

    except Exception as e:
        logger.error("Failed to fetch webpage", url=url, error=str(e))
        return None


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_document(self, source_id: str):
    """
    Process an uploaded document or webpage for indexing.

    This task:
    1. Fetches content (from metadata or URL)
    2. Chunks the content into smaller pieces
    3. Generates embeddings and stores in ChromaDB
    4. Updates the source record with chunk count

    Args:
        source_id: The UUID of the KnowledgeSource to process
    """
    from src.core.database import async_session_maker
    from src.models.knowledge import KnowledgeSource
    from src.services.retriever import HybridRetriever

    async def run():
        async with async_session_maker() as session:
            source = await session.get(KnowledgeSource, uuid.UUID(source_id))
            if not source:
                logger.error("Knowledge source not found", source_id=source_id)
                return {"status": "error", "message": "Source not found"}

            # Update status
            source.status = "processing"
            await session.commit()

            try:
                logger.info(
                    "Processing document",
                    source_id=source_id,
                    source_type=source.source_type,
                    filename=source.filename,
                    url=source.url,
                )

                content = None

                # Get content based on source type
                if source.source_type == "webpage":
                    # For webpages, check metadata first, then fetch
                    content = source.extra_metadata.get("content")
                    if not content and source.url:
                        content = await fetch_webpage_content(source.url)

                elif source.source_type in ("pdf", "docx", "txt", "csv", "markdown"):
                    # For documents, get from metadata (base64 encoded)
                    file_content_b64 = source.extra_metadata.get("file_content_b64")
                    if file_content_b64:
                        file_bytes = base64.b64decode(file_content_b64)
                        content = extract_text_from_file(file_bytes, source.source_type)

                        # Clear the base64 content from metadata after extraction
                        # to save database space
                        metadata = dict(source.extra_metadata)
                        metadata.pop("file_content_b64", None)
                        source.extra_metadata = metadata

                if not content or len(content.strip()) < 50:
                    logger.warning(
                        "Insufficient content for indexing",
                        source_id=source_id,
                        content_length=len(content) if content else 0,
                    )
                    source.status = "failed"
                    source.error_message = "Insufficient content extracted"
                    await session.commit()
                    return {"status": "failed", "message": "Insufficient content"}

                # Chunk the content
                chunks = chunk_text(content)

                if not chunks:
                    logger.warning("No chunks generated", source_id=source_id)
                    source.status = "failed"
                    source.error_message = "No chunks generated from content"
                    await session.commit()
                    return {"status": "failed", "message": "No chunks generated"}

                logger.info(
                    "Content chunked",
                    source_id=source_id,
                    chunk_count=len(chunks),
                    content_length=len(content),
                )

                # Prepare documents for ChromaDB
                documents = []
                for chunk in chunks:
                    doc_id = f"{source_id}_{chunk['chunk_index']}"
                    documents.append({
                        "id": doc_id,
                        "content": chunk["content"],
                        "metadata": {
                            "source_id": source_id,
                            "tenant_id": str(source.tenant_id),
                            "source_type": source.source_type,
                            "url": source.url or "",
                            "title": source.title or source.filename or "",
                            "chunk_index": chunk["chunk_index"],
                        },
                    })

                # Initialize retriever and add documents
                retriever = HybridRetriever(str(source.tenant_id))

                # Delete any existing chunks for this source first
                await retriever.delete_by_source(source_id)

                # Add new chunks
                added_count = await retriever.add_documents(documents)

                # Update source record
                source.status = "indexed"
                source.last_indexed_at = datetime.utcnow()
                source.chunk_count = added_count

                logger.info(
                    "Document indexed successfully",
                    source_id=source_id,
                    chunk_count=added_count,
                )

            except Exception as e:
                logger.error(
                    "Document processing failed",
                    source_id=source_id,
                    error=str(e),
                )
                source.status = "failed"
                source.error_message = str(e)

                # Retry with exponential backoff
                await session.commit()
                raise self.retry(exc=e)

            await session.commit()

            return {
                "status": source.status,
                "chunk_count": source.chunk_count,
            }

    return run_async(run())


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def reprocess_document(self, source_id: str):
    """
    Re-process a document (e.g., after updating chunking strategy).

    Args:
        source_id: The UUID of the KnowledgeSource to reprocess
    """
    from src.core.database import async_session_maker
    from src.models.knowledge import KnowledgeSource
    from src.services.retriever import HybridRetriever

    async def run():
        async with async_session_maker() as session:
            source = await session.get(KnowledgeSource, uuid.UUID(source_id))
            if not source:
                logger.error("Knowledge source not found", source_id=source_id)
                return {"status": "error", "message": "Source not found"}

            logger.info(
                "Reprocessing document",
                source_id=source_id,
                previous_chunks=source.chunk_count,
            )

            # Delete existing vectors from ChromaDB
            try:
                retriever = HybridRetriever(str(source.tenant_id))
                await retriever.delete_by_source(source_id)
            except Exception as e:
                logger.warning("Failed to delete existing vectors", error=str(e))

            # Reset and reprocess
            source.status = "pending"
            source.chunk_count = 0
            await session.commit()

            # Queue the processing task
            process_document.delay(source_id)

            return {"status": "queued"}

    return run_async(run())


@shared_task
def cleanup_failed_documents():
    """
    Periodic task to cleanup or retry failed document processing.
    """
    from src.core.database import async_session_maker
    from src.models.knowledge import KnowledgeSource
    from sqlalchemy import select

    async def run():
        async with async_session_maker() as session:
            # Find failed sources older than 1 hour
            result = await session.execute(
                select(KnowledgeSource).where(
                    KnowledgeSource.status == "failed",
                )
            )
            sources = result.scalars().all()

            retried_count = 0
            for source in sources:
                # Check retry attempts
                attempts = source.extra_metadata.get("retry_attempts", 0)

                if attempts < 3:
                    # Retry processing
                    source.extra_metadata = {
                        **source.extra_metadata,
                        "retry_attempts": attempts + 1,
                    }
                    source.status = "pending"
                    await session.flush()

                    process_document.delay(str(source.id))
                    retried_count += 1

            await session.commit()

            logger.info("Cleanup completed", retried=retried_count)
            return {"retried": retried_count}

    return run_async(run())
