"""
Web Crawling Tasks
Celery tasks for website crawling and indexing.
"""

import asyncio
from datetime import datetime
from typing import Optional
import uuid

from celery import shared_task
import structlog

logger = structlog.get_logger()


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def crawl_website(self, job_id: str):
    """
    Celery task to crawl a website.
    
    Args:
        job_id: The UUID of the CrawlJob to process
    """
    from src.core.database import async_session_maker
    from src.models.knowledge import CrawlJob, KnowledgeSource
    from src.services.crawler import WebCrawler

    async def run():
        async with async_session_maker() as session:
            job = await session.get(CrawlJob, uuid.UUID(job_id))
            if not job:
                logger.error("Crawl job not found", job_id=job_id)
                return {"status": "error", "message": "Job not found"}

            # Update job status
            job.status = "running"
            job.started_at = datetime.utcnow()
            await session.commit()

            try:
                logger.info("Starting web crawl", job_id=job_id, url=job.root_url)
                
                # Initialize crawler
                crawler = WebCrawler(
                    root_url=job.root_url,
                    max_pages=job.config.get("max_pages", 500),
                    include_patterns=job.config.get("include_patterns"),
                    exclude_patterns=job.config.get("exclude_patterns"),
                )

                # Run the crawl
                results = await crawler.crawl()

                # Update job with results
                job.pages_discovered = len(crawler.visited)
                job.pages_failed = len(crawler.visited) - len(results)
                
                # Create knowledge sources for each page and queue processing
                from src.tasks.document_tasks import process_document

                created_sources = []
                for page in results:
                    # page is a CrawledPage dataclass with: url, title, content, content_hash, links
                    content = page.content
                    if not content or len(content) < 100:
                        continue  # Skip pages with too little content

                    source = KnowledgeSource(
                        tenant_id=job.tenant_id,
                        source_type="webpage",
                        title=page.title or "Untitled",
                        url=page.url,
                        status="pending",  # Will be processed for embedding
                        content_hash=page.content_hash,
                        extra_metadata={
                            "crawl_job_id": str(job.id),
                            "content_length": len(content),
                            "content": content,  # Store content for processing
                        },
                    )
                    session.add(source)
                    created_sources.append(source)

                # Flush to get IDs for all sources
                await session.flush()

                # Queue processing for each source
                for source in created_sources:
                    process_document.delay(str(source.id))

                job.status = "completed"
                job.completed_at = datetime.utcnow()
                job.pages_crawled = len(created_sources)
                
                logger.info(
                    "Crawl completed",
                    job_id=job_id,
                    pages_crawled=len(results),
                )

            except Exception as e:
                logger.error("Crawl failed", job_id=job_id, error=str(e))
                job.status = "failed"
                job.error_message = str(e)
                job.completed_at = datetime.utcnow()
                
                # Retry with exponential backoff
                raise self.retry(exc=e)

            await session.commit()
            
            return {
                "status": job.status,
                "pages_crawled": job.pages_crawled,
            }

    return run_async(run())


@shared_task
def recrawl_scheduled():
    """
    Periodic task to re-crawl websites on schedule.
    Called by Celery Beat.
    """
    from src.core.database import async_session_maker
    from src.models.knowledge import CrawlJob
    from sqlalchemy import select

    async def run():
        async with async_session_maker() as session:
            # Find jobs scheduled for daily/weekly recrawl
            result = await session.execute(
                select(CrawlJob).where(
                    CrawlJob.status == "completed",
                    CrawlJob.config["crawl_frequency"].astext.in_(["daily", "weekly"]),
                )
            )
            jobs = result.scalars().all()

            queued_count = 0
            for job in jobs:
                frequency = job.config.get("crawl_frequency", "manual")
                
                # Check if it's time to recrawl
                if job.completed_at:
                    hours_since_crawl = (
                        datetime.utcnow() - job.completed_at
                    ).total_seconds() / 3600
                    
                    should_recrawl = (
                        (frequency == "daily" and hours_since_crawl >= 24) or
                        (frequency == "weekly" and hours_since_crawl >= 168)
                    )
                    
                    if should_recrawl:
                        # Create a new crawl job
                        new_job = CrawlJob(
                            tenant_id=job.tenant_id,
                            root_url=job.root_url,
                            config=job.config,
                            status="queued",
                        )
                        session.add(new_job)
                        await session.flush()
                        
                        # Queue the crawl
                        crawl_website.delay(str(new_job.id))
                        queued_count += 1

            await session.commit()
            
            logger.info("Scheduled recrawl check completed", queued=queued_count)
            return {"queued": queued_count}

    return run_async(run())
