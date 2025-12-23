-- ================================================
-- KEYBRIDGE DATABASE - MASTER REBUILD SCRIPT
-- ================================================
-- Description: Complete database rebuild from scratch
-- Version: 3.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================
-- 
-- WARNING: THIS SCRIPT WILL DESTROY THE EXISTING DATABASE!
--          ALL DATA WILL BE PERMANENTLY DELETED!
--
-- Execute this script to rebuild the entire KeyBridge database
-- from scratch with all tables, indexes, functions, triggers,
-- views, and seed data.
--
-- Usage:
--   psql -U postgres -f REBUILD_DATABASE.sql
--
-- Or from PowerShell:
--   .\rebuild.ps1
--
-- ================================================

\echo ''
\echo '================================================'
\echo 'KEYBRIDGE DATABASE REBUILD'
\echo '================================================'
\echo 'WARNING: This will DELETE all existing data!'
\echo 'Press Ctrl+C to cancel, or wait 5 seconds...'
\echo '================================================'
\echo ''

-- Pause for 5 seconds (PostgreSQL doesn't have native sleep, so we use pg_sleep)
SELECT pg_sleep(5);

\echo ''
\echo '================================================'
\echo 'Starting database rebuild...'
\echo '================================================'
\echo ''

-- ================================================
-- STEP 1: INITIALIZE DATABASE
-- ================================================
\echo '================================================'
\echo 'Step 1/9: Initializing database...'
\echo '  - Terminating existing connections'
\echo '  - Dropping and recreating database'
\echo '  - Creating extensions'
\echo '  - Defining custom types (6 ENUM types)'
\echo '================================================'
\i 01_initialize_database.sql

-- ================================================
-- STEP 2: CREATE CORE TABLES
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 2/9: Creating core tables...'
\echo '  - users (authentication & profiles)'
\echo '  - otp_codes (email verification)'
\echo '  - refresh_tokens (JWT tokens)'
\echo '  - profile_pictures (avatar uploads)'
\echo '================================================'
\i 02_create_core_tables.sql

-- ================================================
-- STEP 3: CREATE SESSION TABLES
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 3/9: Creating session tables...'
\echo '  - sessions (file transfer sessions)'
\echo '  - files (encrypted file metadata)'
\echo '  - key_fragments (split-key scheme)'
\echo '  - dh_keys (Diffie-Hellman exchange)'
\echo '  - vrh_records (Variable Round Hash)'
\echo '================================================'
\i 03_create_session_tables.sql

-- ================================================
-- STEP 4: CREATE AUDIT TABLES
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 4/9: Creating audit & security tables...'
\echo '  - transactions (session activities)'
\echo '  - audit_logs (comprehensive audit trail)'
\echo '  - security_logs (security events)'
\echo '  - deleted_sessions_archive (deletion history)'
\echo '================================================'
\i 04_create_audit_tables.sql

-- ================================================
-- STEP 5: CREATE INDEXES
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 5/9: Creating performance indexes...'
\echo '  - Regular indexes (50+)'
\echo '  - Partial indexes (10+)'
\echo '  - GIN indexes for JSONB (4)'
\echo '  - Unique indexes (8+)'
\echo '================================================'
\i 05_create_indexes.sql

-- ================================================
-- STEP 6: CREATE FUNCTIONS
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 6/9: Creating functions & procedures...'
\echo '  - Session management functions'
\echo '  - User management functions'
\echo '  - Cleanup & maintenance functions'
\echo '  - Security logging functions'
\echo '  - Deletion & archiving procedures'
\echo '================================================'
\i 06_create_functions.sql

-- ================================================
-- STEP 7: CREATE TRIGGERS
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 7/9: Creating triggers...'
\echo '  - Timestamp update triggers'
\echo '  - Session archiving triggers'
\echo '  - Validation triggers'
\echo '  - Business logic triggers'
\echo '  - Security audit triggers'
\echo '================================================'
\i 07_create_triggers.sql

-- ================================================
-- STEP 8: CREATE VIEWS
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 8/9: Creating views...'
\echo '  - Active sessions view'
\echo '  - User statistics view'
\echo '  - Security audit views'
\echo '  - File access audit view'
\echo '  - Session timeline view'
\echo '  - Materialized view (user_session_summary)'
\echo '================================================'
\i 08_create_views.sql

-- ================================================
-- STEP 9: LOAD SEED DATA
-- ================================================
\echo ''
\echo '================================================'
\echo 'Step 9/9: Loading seed data...'
\echo '  - Default admin account'
\echo '  - Test user account (development)'
\echo '================================================'
\i 09_insert_seed_data.sql

-- ================================================
-- REBUILD COMPLETE - VERIFICATION
-- ================================================
\echo ''
\echo '================================================'
\echo 'Database Rebuild Complete!'
\echo '================================================'

-- Count tables
\echo ''
\echo 'Verifying database structure...'
\echo ''

SELECT 
    'Tables Created: ' || COUNT(*) AS summary
FROM information_schema.tables 
WHERE table_schema = 'public' 
  AND table_type = 'BASE TABLE';

-- Count indexes
SELECT 
    'Indexes Created: ' || COUNT(*) AS summary
FROM pg_indexes 
WHERE schemaname = 'public';

-- Count functions
SELECT 
    'Functions Created: ' || COUNT(DISTINCT proname) AS summary
FROM pg_proc 
WHERE pronamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')
  AND prokind = 'f';

-- Count triggers
SELECT 
    'Triggers Created: ' || COUNT(*) AS summary
FROM information_schema.triggers 
WHERE trigger_schema = 'public';

-- Count views
SELECT 
    'Views Created: ' || COUNT(*) AS summary
FROM information_schema.views 
WHERE table_schema = 'public';

-- Count materialized views
SELECT 
    'Materialized Views: ' || COUNT(*) AS summary
FROM pg_matviews 
WHERE schemaname = 'public';

-- Count users
SELECT 
    'User Accounts: ' || COUNT(*) AS summary
FROM users;

\echo ''
\echo '================================================'
\echo 'DATABASE STRUCTURE SUMMARY'
\echo '================================================'
\echo ''

-- List all tables
\echo 'Tables:'
SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;

\echo ''
\echo '================================================'
\echo 'IMPORTANT: DEFAULT CREDENTIALS'
\echo '================================================'
\echo 'Admin Account:'
\echo '  Email: admin@keybridge.local'
\echo '  Password: Admin@KeyBridge2025'
\echo ''
\echo 'Test Account:'
\echo '  Email: testuser@gmail.com'
\echo '  Password: TestUser@2025'
\echo ''
\echo '⚠️  CHANGE THESE PASSWORDS IMMEDIATELY!'
\echo '⚠️  Remove test accounts in production!'
\echo '================================================'
\echo ''
\echo 'Next Steps:'
\echo '  1. Test database connection from application'
\echo '  2. Verify all tables are accessible'
\echo '  3. Test user authentication'
\echo '  4. Change default admin password'
\echo '  5. Configure application environment variables'
\echo '================================================'
\echo ''
\echo 'Database rebuild successful! ✓'
\echo ''
\echo 'Functions: 7 utility functions'
\echo 'Triggers: 6 automated triggers'
\echo 'Views: 6 reporting views'
\echo '================================================'

-- Display table statistics
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;
