"""
Standalone script to create test tenant in database.
Uses psycopg2 for direct database connection.
"""

import psycopg2
import uuid
from datetime import datetime

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'user': 'postgres',
    'password': 'postgres',
    'database': 'axobot'
}

# Test tenant ID
TEST_TENANT_ID = '11111111-1111-1111-1111-111111111111'


def seed_database():
    """Create test tenant and widget config."""

    try:
        # Connect to database
        print("Connecting to database...")
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        # Check if tenant exists
        cur.execute("SELECT id, name, is_active FROM tenants WHERE id = %s", (TEST_TENANT_ID,))
        existing = cur.fetchone()

        if existing:
            print(f"[OK] Tenant already exists: {existing[0]}")
            print(f"  Name: {existing[1]}")
            print(f"  Active: {existing[2]}")
        else:
            # Create tenant
            print("Creating tenant...")
            cur.execute("""
                INSERT INTO tenants (
                    id, name, email, website_url, api_key_hash, plan, is_active, created_at, updated_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                TEST_TENANT_ID,
                'Development Tenant',
                'dev@localhost.com',
                'http://localhost:5173',
                'dev_api_key_hash_for_testing',
                'free',
                True,
                datetime.utcnow(),
                datetime.utcnow()
            ))
            print(f"[OK] Created tenant: {TEST_TENANT_ID}")

        # Check widget config
        cur.execute("SELECT enabled FROM widget_configs WHERE tenant_id = %s", (TEST_TENANT_ID,))
        widget = cur.fetchone()

        if widget:
            print(f"[OK] Widget config exists and is {'enabled' if widget[0] else 'disabled'}")
        else:
            # Create widget config
            print("Creating widget config...")
            widget_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO widget_configs (
                    id, tenant_id, enabled, bot_name, primary_color, secondary_color,
                    position, greeting, placeholder, language, show_sources, collect_feedback,
                    created_at, updated_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                widget_id,
                TEST_TENANT_ID,
                True,
                'AxoBot Assistant',
                '#4F46E5',
                '#818CF8',
                'bottom-right',
                'Hi! How can I help you today?',
                'Type your message...',
                'en',
                True,
                True,
                datetime.utcnow(),
                datetime.utcnow()
            ))
            print("[OK] Widget config created!")

        # Check and create default tools
        print("\nChecking default tools...")

        default_tools = [
            {
                'name': 'capture_lead',
                'description': 'Capture visitor information as a lead',
                'tool_type': 'native',
                'parameters_schema': {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Visitor's name"},
                        "email": {"type": "string", "description": "Visitor's email"},
                        "company": {"type": "string", "description": "Company name"},
                        "message": {"type": "string", "description": "Additional message"},
                    },
                    "required": ["email"],
                },
                'confirmation_required': False,
            },
            {
                'name': 'book_demo',
                'description': 'Book a product demo with the sales team',
                'tool_type': 'calendly',
                'parameters_schema': {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Full name"},
                        "email": {"type": "string", "description": "Email address"},
                        "company": {"type": "string", "description": "Company name"},
                        "preferred_date": {"type": "string", "description": "Preferred date (YYYY-MM-DD)"},
                    },
                    "required": ["name", "email"],
                },
                'confirmation_required': True,
                'confirmation_message': "I'll help you book a demo for {name}. Should I proceed?",
            },
            {
                'name': 'human_handoff',
                'description': 'Transfer conversation to a human agent',
                'tool_type': 'native',
                'parameters_schema': {
                    "type": "object",
                    "properties": {
                        "reason": {"type": "string", "description": "Reason for handoff"},
                        "priority": {"type": "string", "enum": ["low", "medium", "high"], "description": "Priority level"},
                    },
                },
                'confirmation_required': True,
                'confirmation_message': "Would you like me to connect you with a human agent?",
            },
        ]

        import json
        for tool in default_tools:
            cur.execute("SELECT id FROM tools WHERE tenant_id = %s AND name = %s", (TEST_TENANT_ID, tool['name']))
            if cur.fetchone():
                print(f"  [OK] Tool '{tool['name']}' already exists")
            else:
                tool_id = str(uuid.uuid4())
                cur.execute("""
                    INSERT INTO tools (
                        id, tenant_id, name, description, tool_type, parameters_schema,
                        config, confirmation_required, confirmation_message, enabled, created_at, updated_at
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                """, (
                    tool_id,
                    TEST_TENANT_ID,
                    tool['name'],
                    tool['description'],
                    tool['tool_type'],
                    json.dumps(tool['parameters_schema']),
                    json.dumps({}),
                    tool['confirmation_required'],
                    tool.get('confirmation_message'),
                    True,
                    datetime.utcnow(),
                    datetime.utcnow()
                ))
                print(f"  [OK] Created tool: {tool['name']}")

        # Commit changes
        conn.commit()

        print("\n[OK] Database seed completed successfully!")
        print(f"  Tenant ID: {TEST_TENANT_ID}")
        print(f"  Use this in your widget initialization")
        print(f"\n  The widget should now be able to connect!")

        # Close connection
        cur.close()
        conn.close()

    except psycopg2.Error as e:
        print(f"\n[ERROR] Database error: {e}")
        return False
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = seed_database()
    exit(0 if success else 1)
