-- ================================================
-- SEED DATA
-- Initial data for testing and development
-- ================================================
-- Version: 2.0
-- Description: Create default admin user and sample data
-- ================================================

-- Create default admin user (password: Admin@KeyBridge2025)
-- Password hash generated using Argon2id (time_cost=3, memory_cost=65536, parallelism=4)
INSERT INTO users (email, password_hash, name, role, status, email_verified, is_active)
VALUES (
    'admin@keybridge.local',
    '$argon2id$v=19$m=65536,t=3,p=4$fh92I56zR0AhbOJZ8BoKPA$eowvy+oTkQ3ak51gXcYDMc0LMHW3NzNeZbhdqadIVG0',
    'System Administrator',
    'ADMIN',
    'OFFLINE',
    TRUE,
    TRUE
) ON CONFLICT (email) DO NOTHING;

COMMENT ON TABLE users IS 'Default admin user created: admin@keybridge.local (password should be changed on first login)';

-- Sample normal user for testing (password: TestUser@2025)
-- Password hash generated using Argon2id (time_cost=3, memory_cost=65536, parallelism=4)
INSERT INTO users (email, password_hash, name, role, status, email_verified, is_active)
VALUES (
    'testuser@gmail.com',
    '$argon2id$v=19$m=65536,t=3,p=4$BgYPwECHioMpbSM4p9IzbQ$XuzFJLIlXDZJfstgFYCNDQGMITNT5iuxkZT2hcOQPhI',
    'Test User',
    'NORMAL_USER',
    'OFFLINE',
    TRUE,
    TRUE
) ON CONFLICT (email) DO NOTHING;

-- Success message
DO $$
BEGIN
    RAISE NOTICE '================================================';
    RAISE NOTICE 'Database initialized successfully!';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'Default admin user: admin@keybridge.local';
    RAISE NOTICE 'Password: Admin@KeyBridge2025';
    RAISE NOTICE '';
    RAISE NOTICE 'Test user: testuser@gmail.com';
    RAISE NOTICE 'Password: TestUser@2025';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'IMPORTANT: Change default passwords immediately!';
    RAISE NOTICE 'All passwords are hashed with Argon2id';
    RAISE NOTICE '================================================';
END $$;
