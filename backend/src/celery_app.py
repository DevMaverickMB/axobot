"""
Celery Application Configuration
Handles async task processing for the AxoBot backend.
"""

from celery import Celery
import os

# Get configuration from environment
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")

# Create Celery app
app = Celery(
    "axobot",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
    include=[
        "src.tasks.crawl_tasks",
        "src.tasks.document_tasks",
    ],
)

# Celery configuration
app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_concurrency=4,
    
    # Result settings
    result_expires=3600,  # 1 hour
    
    # Rate limiting
    task_default_rate_limit="10/m",
    
    # Retry settings
    task_default_retry_delay=60,  # 1 minute
    task_max_retries=3,
    
    # Task routes (optional - for different queues)
    task_routes={
        "src.tasks.crawl_tasks.*": {"queue": "crawl"},
        "src.tasks.document_tasks.*": {"queue": "documents"},
    },
)

# Optional: Beat schedule for periodic tasks
app.conf.beat_schedule = {
    # Example: Re-crawl websites daily
    # "recrawl-websites": {
    #     "task": "src.tasks.crawl_tasks.recrawl_scheduled",
    #     "schedule": crontab(hour=2, minute=0),  # 2 AM daily
    # },
}
