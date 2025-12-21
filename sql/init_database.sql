-- ================================================
-- Key-Bridge Database Master Initialization Script
-- ================================================
-- Version: 1.0
-- Description: Execute all migrations in correct order
-- Usage: psql -U postgres -d keybridge -f sql/init_database.sql
-- ================================================

\echo '================================================'
\echo 'Key-Bridge Database Initialization'
\echo '================================================'
\echo ''

-- Ensure we're connected to the correct database
\echo 'Current database:'
SELECT current_database();
\echo ''

-- ================================================
-- Step 1: Initialize Database
-- ================================================
\echo '>>> Step 1/8: Initializing database (extensions and types)...'
\i sql/001_init_database.sql
\echo '✓ Database initialization complete'
\echo ''

-- ================================================
-- Step 2: Create Users Table
-- ================================================
\echo '>>> Step 2/8: Creating users and authentication tables...'
\i sql/002_users_table.sql
\echo '✓ Users table created'
\echo ''

-- ================================================
-- Step 3: Create Sessions Table
-- ================================================
\echo '>>> Step 3/8: Creating sessions table...'
\i sql/003_sessions_table.sql
\echo '✓ Sessions table created'
\echo ''

-- ================================================
-- Step 4: Create Audit Logs Table
-- ================================================
\echo '>>> Step 4/8: Creating audit logs table...'
\i sql/004_audit_logs.sql
\echo '✓ Audit logs table created'
\echo ''

-- ================================================
-- Step 5: Create Functions
-- ================================================
\echo '>>> Step 5/8: Creating database functions...'
\i sql/005_functions.sql
\echo '✓ Functions created'
\echo ''

-- ================================================
-- Step 6: Create Triggers
-- ================================================
\echo '>>> Step 6/8: Creating database triggers...'
\i sql/006_triggers.sql
\echo '✓ Triggers created'
\echo ''

-- ================================================
-- Step 7: Create Cryptographic Tables
-- ================================================
\echo '>>> Step 7/8: Creating cryptographic tables...'
\i sql/008_crypto_tables.sql
\echo '✓ Crypto tables created'
\echo ''

-- ================================================
-- Step 8: Seed Initial Data
-- ================================================
\echo '>>> Step 8/8: Seeding initial data...'
\i sql/007_seed_data.sql
\echo '✓ Seed data inserted'
\echo ''

-- ================================================
-- Verification
-- ================================================
\echo '================================================'
\echo 'Database Schema Verification'
\echo '================================================'

\echo ''
\echo 'Tables:'
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_type = 'BASE TABLE'
ORDER BY table_name;

\echo ''
\echo 'Custom Types:'
SELECT typname 
FROM pg_type 
WHERE typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')
AND typtype = 'e'
ORDER BY typname;

\echo ''
\echo 'Functions:'
SELECT routine_name 
FROM information_schema.routines 
WHERE routine_schema = 'public'
AND routine_type = 'FUNCTION'
ORDER BY routine_name;

\echo ''
\echo 'Triggers:'
SELECT trigger_name, event_object_table 
FROM information_schema.triggers 
WHERE trigger_schema = 'public'
ORDER BY event_object_table, trigger_name;

\echo ''
\echo '================================================'
\echo '✓ Database initialization complete!'
\echo '================================================'
\echo ''
\echo 'Summary:'
\echo '  • Users table: Ready for authentication'
\echo '  • Sessions table: Ready for file transfers'
\echo '  • Audit logs: Ready for security tracking'
\echo '  • Crypto tables: Ready for X25519 DH & split-key encryption'
\echo '  • Functions: 5 stored procedures created'
\echo '  • Triggers: 4 automated actions configured'
\echo ''
\echo 'Next Steps:'
\echo '  1. Change default admin password'
\echo '  2. Configure backend connection string'
\echo '  3. Test authentication endpoints'
\echo '  4. Review audit logs configuration'
\echo ''
