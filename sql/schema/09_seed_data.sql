-- ================================================
-- SEED DATA
-- Initial data for testing and development
-- ================================================
-- Version: 2.0
-- Description: Create default admin user and sample data
-- ================================================

-- Create default admin user (password: Admin@123)
-- Password hash is for 'Admin@123' using Argon2id
INSERT INTO users (email, password_hash, name, role, status, email_verified, is_active)
VALUES (
    'admin@keybridge.local',
    '$argon2id$v=19$m=65536,t=3,p=4$1234567890abcdef$abcdefghijklmnopqrstuvwxyz1234567890ABCDEFGH',
    'System Administrator',
    'ADMIN',
    'OFFLINE',
    TRUE,
    TRUE
) ON CONFLICT (email) DO NOTHING;

-- Note: In production, generate a secure password hash using your application's hashing function
-- The above hash is a placeholder and should be replaced with a real Argon2id hash

COMMENT ON TABLE users IS 'Default admin user created: admin@keybridge.local (password should be changed on first login)';

-- Sample normal user for testing (password: User@123)
INSERT INTO users (email, password_hash, name, role, status, email_verified, is_active)
VALUES (
    'testuser@gmail.com',
    '$argon2id$v=19$m=65536,t=3,p=4$1234567890abcdef$abcdefghijklmnopqrstuvwxyz1234567890ABCDEFGH',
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
    RAISE NOTICE 'Test user: testuser@gmail.com';
    RAISE NOTICE 'Default password for both: (Please set via application)';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'IMPORTANT: Change default passwords immediately!';
    RAISE NOTICE '================================================';
END $$;
