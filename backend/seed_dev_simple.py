"""
Simple seed script to create a test tenant for development.
This uses the existing app's configuration and database setup.
"""

import asyncio
import sys
import uuid
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from datetime import datetime
from sqlalchemy import select

# Import from the app
from src.core.config import settings
from src.core.database import get_db, init_db
from src.models.tenant import Tenant, WidgetConfig

# Test tenant ID - use this in the widget
TEST_TENANT_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")


async def seed_database():
    """Create test tenant and widget config."""

    # Initialize database connection
    await init_db()

    async for db in get_db():
        # Check if tenant exists
        result = await db.execute(select(Tenant).where(Tenant.id == TEST_TENANT_ID))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"✓ Tenant already exists: {TEST_TENANT_ID}")
            print(f"  Name: {existing.name}")
            print(f"  Active: {existing.is_active}")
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
            db.add(tenant)
            await db.flush()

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
            db.add(widget_config)

            await db.commit()
            print(f"✓ Created test tenant: {TEST_TENANT_ID}")
            print("  Use this tenant ID in the widget configuration!")

        # Check widget config
        result = await db.execute(
            select(WidgetConfig).where(WidgetConfig.tenant_id == TEST_TENANT_ID)
        )
        widget = result.scalar_one_or_none()
        if widget:
            print(f"✓ Widget config exists and is {'enabled' if widget.enabled else 'disabled'}")
        else:
            print("⚠ Widget config not found - creating one...")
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
            db.add(widget_config)
            await db.commit()
            print("✓ Widget config created!")

        break


if __name__ == "__main__":
    try:
        asyncio.run(seed_database())
        print("\n✓ Database seed completed successfully!")
        print(f"  Tenant ID: {TEST_TENANT_ID}")
        print(f"  Use this in your widget initialization")
    except Exception as e:
        print(f"\n✗ Error seeding database: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
