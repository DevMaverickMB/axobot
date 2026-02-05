"""
Knowledge Base Endpoints
Handles website crawling, document uploads, and knowledge management.
"""

from datetime import datetime
from typing import Optional, List
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from pydantic import BaseModel, HttpUrl
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from src.core.config import settings
from src.core.database import get_db
from src.models.knowledge import KnowledgeSource, CrawlJob


router = APIRouter()
logger = structlog.get_logger()


# --- Schemas ---

class CrawlConfig(BaseModel):
    """Configuration for website crawling."""
    max_pages: int = 500
    include_patterns: Optional[List[str]] = None
    exclude_patterns: Optional[List[str]] = None
    crawl_frequency: str = "manual"  # manual, daily, weekly


class CrawlRequest(BaseModel):
    """Request to initiate a website crawl."""
    root_url: HttpUrl
    config: Optional[CrawlConfig] = None


class CrawlJobResponse(BaseModel):
    """Crawl job status response."""
    job_id: str
    status: str
    root_url: str
    pages_discovered: int
    pages_crawled: int
    pages_failed: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]


class KnowledgeSourceResponse(BaseModel):
    """Knowledge source response."""
    id: str
    source_type: str
    title: Optional[str]
    url: Optional[str]
    filename: Optional[str]
    status: str
    chunk_count: int
    created_at: datetime
    last_indexed_at: Optional[datetime]


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    document_id: str
    filename: str
    status: str
    file_size_bytes: int


# --- Endpoints ---

@router.post("/crawl", response_model=CrawlJobResponse, status_code=202)
async def initiate_crawl(
    request: CrawlRequest,
    tenant_id: str = Query(..., description="Tenant ID"),  # TODO: Get from auth
    db: AsyncSession = Depends(get_db),
):
    """
    Initiate a website crawl to index content.
    Returns immediately with job ID for tracking.
    """
    # Create crawl job
    job = CrawlJob(
        tenant_id=uuid.UUID(tenant_id),
        root_url=str(request.root_url),
        config=request.config.model_dump() if request.config else {},
        status="queued",
    )
    db.add(job)
    await db.flush()

    # Queue the crawl task
    from src.tasks.crawl_tasks import crawl_website
    crawl_website.delay(str(job.id))

    logger.info("Crawl job created", job_id=str(job.id), url=str(request.root_url))

    return CrawlJobResponse(
        job_id=str(job.id),
        status=job.status,
        root_url=job.root_url,
        pages_discovered=job.pages_discovered,
        pages_crawled=job.pages_crawled,
        pages_failed=job.pages_failed,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
    )


@router.get("/crawl/{job_id}", response_model=CrawlJobResponse)
async def get_crawl_status(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get the status of a crawl job.
    """
    job = await db.get(CrawlJob, uuid.UUID(job_id))
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    return CrawlJobResponse(
        job_id=str(job.id),
        status=job.status,
        root_url=job.root_url,
        pages_discovered=job.pages_discovered,
        pages_crawled=job.pages_crawled,
        pages_failed=job.pages_failed,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
    )


@router.delete("/crawl/{job_id}")
async def cancel_crawl(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Cancel a running or queued crawl job.
    """
    job = await db.get(CrawlJob, uuid.UUID(job_id))
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    if job.status not in ["queued", "running"]:
        raise HTTPException(status_code=400, detail="Job cannot be cancelled")

    job.status = "cancelled"
    await db.flush()

    return {"status": "cancelled", "job_id": job_id}


@router.post("/documents", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: str = Form(...),
    category: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # Comma-separated
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a document to the knowledge base.
    Supported formats: PDF, DOCX, TXT, CSV, MD
    """
    # Validate file type
    allowed_extensions = {".pdf", ".docx", ".txt", ".csv", ".md"}
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Check file size
    contents = await file.read()
    file_size = len(contents)
    max_size = 50 * 1024 * 1024  # 50MB

    if file_size > max_size:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 50MB")

    # Determine source type
    type_map = {
        ".pdf": "pdf",
        ".docx": "docx",
        ".txt": "txt",
        ".csv": "csv",
        ".md": "markdown",
    }

    # Create knowledge source record
    source = KnowledgeSource(
        tenant_id=uuid.UUID(tenant_id),
        source_type=type_map.get(file_ext, "unknown"),
        filename=file.filename,
        status="pending",
        file_size_bytes=file_size,
        extra_metadata={
            "category": category,
            "tags": tags.split(",") if tags else [],
            "content_type": file.content_type,
        },
    )
    db.add(source)
    await db.flush()

    # Save file content to metadata for processing (for now, store in DB)
    # In production, you'd save to S3 and store the S3 key
    import base64
    source.extra_metadata = {
        **source.extra_metadata,
        "file_content_b64": base64.b64encode(contents).decode("utf-8"),
    }
    await db.flush()

    # Queue processing task
    from src.tasks.document_tasks import process_document
    process_document.delay(str(source.id))

    logger.info("Document uploaded", source_id=str(source.id), filename=file.filename)

    return DocumentUploadResponse(
        document_id=str(source.id),
        filename=file.filename,
        status=source.status,
        file_size_bytes=file_size,
    )


@router.get("/sources", response_model=List[KnowledgeSourceResponse])
async def list_knowledge_sources(
    tenant_id: str = Query(...),
    source_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """
    List all knowledge sources for a tenant.
    """
    query = select(KnowledgeSource).where(
        KnowledgeSource.tenant_id == uuid.UUID(tenant_id)
    )

    if source_type:
        query = query.where(KnowledgeSource.source_type == source_type)
    if status:
        query = query.where(KnowledgeSource.status == status)

    query = query.order_by(KnowledgeSource.created_at.desc())
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    sources = result.scalars().all()

    return [
        KnowledgeSourceResponse(
            id=str(s.id),
            source_type=s.source_type,
            title=s.title,
            url=s.url,
            filename=s.filename,
            status=s.status,
            chunk_count=s.chunk_count,
            created_at=s.created_at,
            last_indexed_at=s.last_indexed_at,
        )
        for s in sources
    ]


@router.delete("/sources/{source_id}")
async def delete_knowledge_source(
    source_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a knowledge source and its indexed content.
    """
    source = await db.get(KnowledgeSource, uuid.UUID(source_id))
    if not source:
        raise HTTPException(status_code=404, detail="Knowledge source not found")

    # Delete vectors from ChromaDB
    from src.services.retriever import HybridRetriever
    try:
        retriever = HybridRetriever(str(source.tenant_id))
        await retriever.delete_by_source(source_id)
    except Exception as e:
        logger.warning("Failed to delete vectors", source_id=source_id, error=str(e))

    await db.delete(source)
    await db.flush()

    logger.info("Knowledge source deleted", source_id=source_id)

    return {"status": "deleted", "source_id": source_id}


@router.post("/sources/{source_id}/reindex")
async def reindex_source(
    source_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Re-index a knowledge source (re-crawl or re-process).
    """
    source = await db.get(KnowledgeSource, uuid.UUID(source_id))
    if not source:
        raise HTTPException(status_code=404, detail="Knowledge source not found")

    source.status = "pending"
    await db.flush()

    # Queue re-processing task
    from src.tasks.document_tasks import process_document
    process_document.delay(str(source.id))

    return {"status": "queued", "source_id": source_id}
