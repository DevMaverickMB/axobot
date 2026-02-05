"""
Web Crawler Service
Crawls websites using Playwright for JavaScript rendering.
"""

from typing import List, Set, Optional
from urllib.parse import urljoin, urlparse
from dataclasses import dataclass
import hashlib
import asyncio

import structlog
import trafilatura
from playwright.async_api import async_playwright, Page, Browser

from src.core.config import settings


logger = structlog.get_logger()


@dataclass
class CrawledPage:
    """Result of crawling a single page."""
    url: str
    title: str
    content: str
    content_hash: str
    links: List[str]


class WebCrawler:
    """
    Crawls websites using headless browser for full JS rendering.
    Extracts main content using trafilatura.
    """

    def __init__(
        self,
        root_url: str,
        max_pages: int = 500,
        include_patterns: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None,
    ):
        self.root_url = root_url
        self.max_pages = max_pages
        self.include_patterns = include_patterns or []
        self.exclude_patterns = exclude_patterns or [
            "/login", "/signin", "/signup", "/register",
            "/admin", "/dashboard", "/account",
            "/cart", "/checkout", "/password",
            "?", "#",
        ]
        self.base_domain = urlparse(root_url).netloc
        self.visited: Set[str] = set()
        self.results: List[CrawledPage] = []

    async def crawl(self) -> List[CrawledPage]:
        """
        Crawl the website starting from root_url.

        Returns:
            List of CrawledPage objects
        """
        logger.info("Starting crawl", url=self.root_url, max_pages=self.max_pages)

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="AxoBot Crawler/1.0 (+https://axobot.ai/bot)"
            )

            try:
                # Try to get sitemap first
                sitemap_urls = await self._fetch_sitemap()

                if sitemap_urls:
                    logger.info("Using sitemap", urls=len(sitemap_urls))
                    queue = sitemap_urls[:self.max_pages]
                else:
                    logger.info("No sitemap, using BFS crawl")
                    queue = [self.root_url]

                # Crawl pages
                while queue and len(self.results) < self.max_pages:
                    url = queue.pop(0)

                    if url in self.visited:
                        continue

                    if not self._should_crawl(url):
                        continue

                    self.visited.add(url)

                    try:
                        page = await context.new_page()
                        result = await self._crawl_page(page, url)
                        await page.close()

                        if result:
                            self.results.append(result)

                            # Add discovered links to queue (if not using sitemap)
                            if not sitemap_urls:
                                for link in result.links:
                                    if link not in self.visited and link not in queue:
                                        queue.append(link)

                        # Rate limiting
                        await asyncio.sleep(1 / settings.CRAWL_RATE_LIMIT)

                    except Exception as e:
                        logger.error("Error crawling page", url=url, error=str(e))

            finally:
                await browser.close()

        logger.info("Crawl completed", pages=len(self.results))
        return self.results

    async def _crawl_page(self, page: Page, url: str) -> Optional[CrawledPage]:
        """Crawl a single page."""
        try:
            # Navigate with timeout
            await page.goto(url, wait_until="networkidle", timeout=settings.CRAWL_TIMEOUT_SECONDS * 1000)

            # Get page title
            title = await page.title()

            # Get HTML content
            html = await page.content()

            # Extract main content using trafilatura
            content = trafilatura.extract(
                html,
                include_links=False,
                include_tables=True,
                include_images=False,
                include_formatting=True,
                output_format="markdown",
            )

            if not content or len(content) < 100:
                logger.debug("Skipping page with little content", url=url)
                return None

            # Generate content hash
            content_hash = hashlib.sha256(content.encode()).hexdigest()

            # Extract internal links
            links = await self._extract_links(page)

            return CrawledPage(
                url=url,
                title=title or "",
                content=content,
                content_hash=content_hash,
                links=links,
            )

        except Exception as e:
            logger.error("Error extracting page", url=url, error=str(e))
            return None

    async def _extract_links(self, page: Page) -> List[str]:
        """Extract internal links from page."""
        links = []

        try:
            hrefs = await page.eval_on_selector_all(
                "a[href]",
                "elements => elements.map(e => e.href)"
            )

            for href in hrefs:
                parsed = urlparse(href)

                # Only include links from same domain
                if parsed.netloc == self.base_domain or not parsed.netloc:
                    # Normalize URL
                    clean_url = f"{parsed.scheme or 'https'}://{parsed.netloc or self.base_domain}{parsed.path}"
                    clean_url = clean_url.rstrip("/")

                    if self._should_crawl(clean_url):
                        links.append(clean_url)

        except Exception as e:
            logger.debug("Error extracting links", error=str(e))

        return list(set(links))

    def _should_crawl(self, url: str) -> bool:
        """Check if URL should be crawled based on patterns."""
        # Check exclude patterns
        for pattern in self.exclude_patterns:
            if pattern in url:
                return False

        # Check include patterns (if specified)
        if self.include_patterns:
            return any(pattern in url for pattern in self.include_patterns)

        # Must be same domain
        parsed = urlparse(url)
        return parsed.netloc == self.base_domain

    async def _fetch_sitemap(self) -> List[str]:
        """Try to fetch and parse sitemap.xml."""
        import httpx

        sitemap_urls = [
            f"{self.root_url}/sitemap.xml",
            f"{self.root_url}/sitemap_index.xml",
        ]

        for sitemap_url in sitemap_urls:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(sitemap_url, timeout=10)

                    if response.status_code == 200:
                        return self._parse_sitemap(response.text)

            except Exception as e:
                logger.debug("Sitemap fetch failed", url=sitemap_url, error=str(e))

        return []

    def _parse_sitemap(self, xml_content: str) -> List[str]:
        """Parse sitemap XML and extract URLs."""
        import re

        urls = []

        # Simple regex parsing (works for most sitemaps)
        loc_pattern = re.compile(r"<loc>([^<]+)</loc>")
        matches = loc_pattern.findall(xml_content)

        for url in matches:
            if self._should_crawl(url):
                urls.append(url)

        return urls


# Celery task wrapper
# from celery import shared_task
#
# @shared_task(bind=True, max_retries=3)
# def crawl_website(self, job_id: str):
#     """Celery task to crawl a website."""
#     import asyncio
#     from src.core.database import async_session_maker
#     from src.models.knowledge import CrawlJob
#
#     async def run():
#         async with async_session_maker() as session:
#             job = await session.get(CrawlJob, job_id)
#             if not job:
#                 return
#
#             job.status = "running"
#             job.started_at = datetime.utcnow()
#             await session.commit()
#
#             try:
#                 crawler = WebCrawler(
#                     root_url=job.root_url,
#                     max_pages=job.config.get("max_pages", 500),
#                     include_patterns=job.config.get("include_patterns"),
#                     exclude_patterns=job.config.get("exclude_patterns"),
#                 )
#
#                 results = await crawler.crawl()
#
#                 # Process and index results
#                 # TODO: Chunk and embed content
#
#                 job.status = "completed"
#                 job.pages_crawled = len(results)
#                 job.completed_at = datetime.utcnow()
#
#             except Exception as e:
#                 job.status = "failed"
#                 job.error_message = str(e)
#
#             await session.commit()
#
#     asyncio.run(run())
