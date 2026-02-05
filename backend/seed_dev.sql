-- Create test tenant for development
-- Tenant ID: 11111111-1111-1111-1111-111111111111

-- Insert tenant if not exists
INSERT INTO tenants (
    id,
    name,
    email,
    website_url,
    api_key_hash,
    plan,
    is_active,
    created_at,
    updated_at
) VALUES (
    '11111111-1111-1111-1111-111111111111',
    'Development Tenant',
    'dev@localhost.com',
    'http://localhost:5173',
    'dev_api_key_hash_for_testing',
    'free',
    true,
    NOW(),
    NOW()
)
ON CONFLICT (id) DO NOTHING;

-- Insert widget config if not exists
INSERT INTO widget_configs (
    id,
    tenant_id,
    enabled,
    bot_name,
    primary_color,
    secondary_color,
    position,
    greeting,
    placeholder,
    language,
    show_sources,
    collect_feedback,
    created_at,
    updated_at
) VALUES (
    gen_random_uuid(),
    '11111111-1111-1111-1111-111111111111',
    true,
    'AxoBot Assistant',
    '#4F46E5',
    '#818CF8',
    'bottom-right',
    'Hi! How can I help you today?',
    'Type your message...',
    'en',
    true,
    true,
    NOW(),
    NOW()
)
ON CONFLICT (tenant_id) DO UPDATE SET
    enabled = EXCLUDED.enabled,
    bot_name = EXCLUDED.bot_name,
    primary_color = EXCLUDED.primary_color,
    secondary_color = EXCLUDED.secondary_color,
    position = EXCLUDED.position,
    greeting = EXCLUDED.greeting,
    placeholder = EXCLUDED.placeholder,
    language = EXCLUDED.language,
    show_sources = EXCLUDED.show_sources,
    collect_feedback = EXCLUDED.collect_feedback,
    updated_at = NOW();

-- Show success message
SELECT 'Tenant created successfully!' as message, id, name FROM tenants WHERE id = '11111111-1111-1111-1111-111111111111';
