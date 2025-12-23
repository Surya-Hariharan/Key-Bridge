-- ================================================
-- SEED DATA
-- ================================================
-- Description: Initial data for testing and default admin account
-- Version: 3.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- DEFAULT ADMIN USER
-- ================================================

-- Admin: admin@keybridge.local
-- Password: Admin@KeyBridge2025
-- Hash: Argon2id (time_cost=3, memory_cost=65536, parallelism=4)
INSERT INTO users (
    email, 
    password_hash, 
    name,
    first_name,
    last_name,
    role, 
    status, 
    email_verified, 
    is_active
) VALUES (
    'admin@keybridge.local',
    '$argon2id$v=19$m=65536,t=3,p=4$fh92I56zR0AhbOJZ8BoKPA$eowvy+oTkQ3ak51gXcYDMc0LMHW3NzNeZbhdqadIVG0',
    'System Administrator',
    'System',
    'Administrator',
    'ADMIN',
    'OFFLINE',
    TRUE,
    TRUE
) ON CONFLICT (email) DO UPDATE SET
    password_hash = EXCLUDED.password_hash,
    name = EXCLUDED.name,
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    role = EXCLUDED.role,
    email_verified = EXCLUDED.email_verified,
    is_active = EXCLUDED.is_active;

-- ================================================
-- TEST USER (OPTIONAL - DEVELOPMENT ONLY)
-- ================================================

-- Test User: testuser@gmail.com
-- Password: TestUser@2025
-- Hash: Argon2id (time_cost=3, memory_cost=65536, parallelism=4)
INSERT INTO users (
    email, 
    password_hash, 
    name,
    first_name,
    last_name,
    role, 
    status, 
    email_verified, 
    is_active
) VALUES (
    'testuser@gmail.com',
    '$argon2id$v=19$m=65536,t=3,p=4$BgYPwECHioMpbSM4p9IzbQ$XuzFJLIlXDZJfstgFYCNDQGMITNT5iuxkZT2hcOQPhI',
    'Test User',
    'Test',
    'User',
    'NORMAL_USER',
    'OFFLINE',
    TRUE,
    TRUE
) ON CONFLICT (email) DO UPDATE SET
    password_hash = EXCLUDED.password_hash,
    name = EXCLUDED.name,
    first_name = EXCLUDED.first_name,
    last_name = EXCLUDED.last_name,
    email_verified = EXCLUDED.email_verified,
    is_active = EXCLUDED.is_active;

-- ================================================
-- INFORMATIONAL MESSAGES
-- ================================================

DO $$
DECLARE
    admin_count INTEGER;
    user_count INTEGER;
BEGIN
    -- Count users
    SELECT COUNT(*) INTO admin_count FROM users WHERE role = 'ADMIN';
    SELECT COUNT(*) INTO user_count FROM users WHERE role = 'NORMAL_USER';
    
    -- Display setup information
    RAISE NOTICE '';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'KeyBridge Database - Seed Data Loaded';
    RAISE NOTICE '================================================';
    RAISE NOTICE '';
    RAISE NOTICE 'ADMIN ACCOUNTS: %', admin_count;
    RAISE NOTICE '  - Email: admin@keybridge.local';
    RAISE NOTICE '  - Password: Admin@KeyBridge2025';
    RAISE NOTICE '';
    RAISE NOTICE 'TEST ACCOUNTS: %', user_count;
    RAISE NOTICE '  - Email: testuser@gmail.com';
    RAISE NOTICE '  - Password: TestUser@2025';
    RAISE NOTICE '';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'SECURITY NOTICE:';
    RAISE NOTICE '  ⚠️  CHANGE DEFAULT PASSWORDS IMMEDIATELY!';
    RAISE NOTICE '  ⚠️  Remove test accounts in production!';
    RAISE NOTICE '';
    RAISE NOTICE 'Password Security:';
    RAISE NOTICE '  - Algorithm: Argon2id';
    RAISE NOTICE '  - Time Cost: 3 iterations';
    RAISE NOTICE '  - Memory Cost: 65536 KB (64 MB)';
    RAISE NOTICE '  - Parallelism: 4 threads';
    RAISE NOTICE '================================================';
    RAISE NOTICE '';
END $$;
