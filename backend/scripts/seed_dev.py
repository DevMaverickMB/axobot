"""
Seed script to create a test tenant for development.
Run this inside the backend container.
"""

import asyncio
import sys
import uuid
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

# Configuration - use localhost for local development
DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/axobot"

# Test tenant ID - use this in the widget
TEST_TENANT_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")

async def seed_database():
    """Create test tenant and widget config."""
    
    engine = create_async_engine(DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        from src.models.tenant import Tenant, WidgetConfig
        
        # Check if tenant exists
        result = await session.execute(select(Tenant).where(Tenant.id == TEST_TENANT_ID))
        existing = result.scalar_one_or_none()
        
        if existing:
            print(f"Tenant already exists: {TEST_TENANT_ID}")
        else:
            # Create tenant
            tenant = Tenant(
                id=TEST_TENANT_ID,
                name="Development Tenant",
                email="dev@localhost.com",
                website_url="http://localhost:5173",
                api_key_hash="dev_api_key_hash_for_testing",
                plan="free",
                is_active=True,
            )
            session.add(tenant)
            await session.flush()
            
            # Create widget config
            widget_config = WidgetConfig(
                tenant_id=TEST_TENANT_ID,
                enabled=True,
                bot_name="AxoBot Assistant",
                primary_color="#4F46E5",
                secondary_color="#818CF8",
                position="bottom-right",
                greeting="Hi! How can I help you today?",
                placeholder="Type your message...",
                language="en",
                show_sources=True,
                collect_feedback=True,
            )
            session.add(widget_config)
            
            await session.commit()
            print(f"Created test tenant: {TEST_TENANT_ID}")
            print("Use this tenant ID in the widget configuration!")
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
