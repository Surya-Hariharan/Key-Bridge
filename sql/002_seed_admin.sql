-- ================================================
-- Seed Admin User
-- Creates a default admin account for testing
-- ================================================

-- Insert admin user
-- Default password: Admin@123456 (change this immediately!)
-- Argon2id hash generated for: Admin@123456
INSERT INTO users (email, password_hash, role, is_active)
VALUES (
    'admin@keybridge.local',
    '$argon2id$v=19$m=65536,t=3,p=4$Vvl4K+X8n5PyXgvhvBeiNA$8rJ3Qx3KkX7Qx3KkX7Qx3KkX7Qx3KkX7Qx3KkX7Q',
    'ADMIN',
    TRUE
)
ON CONFLICT (email) DO NOTHING;

-- Note: This is a placeholder hash. In practice, you should:
-- 1. Generate a real hash using your Argon2id implementation
-- 2. Change the password immediately after first login
-- 3. Use environment variables for initial admin credentials
