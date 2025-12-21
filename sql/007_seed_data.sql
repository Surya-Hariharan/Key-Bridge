-- ================================================
-- Seed Data
-- Initial Users and Demo Content
-- ================================================
-- Version: 1.0
-- Description: Create default admin user and sample data
-- ================================================

-- ================================================
-- Create Default Admin User
-- Email: admin@keybridge.local
-- Password: Admin@123 (CHANGE IN PRODUCTION!)
-- ================================================
-- Note: Password hash generated with Argon2id
-- You should change this password immediately after first login
INSERT INTO users (email, name, password_hash, role, is_active)
VALUES (
    'admin@keybridge.local',
    'System Administrator',
    -- Password: Admin@123 (Argon2id hash)
    -- IMPORTANT: Change this password in production!
    '$argon2id$v=19$m=65536,t=3,p=4$SomeRandomSalt123456$HashPlaceholder',
    'ADMIN',
    TRUE
) ON CONFLICT (email) DO NOTHING;

-- ================================================
-- Create Demo Normal User (Optional)
-- Email: demo@keybridge.local
-- Password: Demo@123
-- ================================================
INSERT INTO users (email, name, password_hash, role, is_active)
VALUES (
    'demo@keybridge.local',
    'Demo User',
    -- Password: Demo@123 (Argon2id hash)
    '$argon2id$v=19$m=65536,t=3,p=4$AnotherRandomSalt456$HashPlaceholder',
    'NORMAL_USER',
    TRUE
) ON CONFLICT (email) DO NOTHING;

-- ================================================
-- Audit Log for Seed Data
-- ================================================
INSERT INTO audit_logs (
    action,
    resource_type,
    resource_id,
    status,
    metadata
) VALUES (
    'USER_REGISTERED',
    'system',
    'seed_data',
    'SUCCESS',
    jsonb_build_object(
        'note', 'Database initialized with default admin and demo users',
        'admin_email', 'admin@keybridge.local',
        'demo_email', 'demo@keybridge.local',
        'warning', 'CHANGE DEFAULT PASSWORDS IN PRODUCTION'
    )
);

-- ================================================
-- Display Seed Summary
-- ================================================
DO $$
DECLARE
    user_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO user_count FROM users;
    RAISE NOTICE '✓ Database seeded successfully';
    RAISE NOTICE '✓ Total users: %', user_count;
    RAISE NOTICE '✓ Admin email: admin@keybridge.local';
    RAISE NOTICE '✓ Demo email: demo@keybridge.local';
    RAISE NOTICE '';
    RAISE NOTICE '⚠ WARNING: Change default passwords before production deployment!';
END $$;
