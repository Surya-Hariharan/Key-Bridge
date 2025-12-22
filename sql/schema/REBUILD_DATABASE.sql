-- ================================================
-- KEYBRIDGE DATABASE REBUILD MASTER SCRIPT
-- ================================================
-- Execute this file to rebuild the entire database
-- ================================================
-- WARNING: This will DROP and RECREATE the database!
--          All existing data will be PERMANENTLY DELETED!
-- ================================================

-- Execute all SQL files in order
\echo '================================================'
\echo 'KeyBridge Database Rebuild Started'
\echo '================================================'

\echo 'Step 1/10: Initializing database...'
\i 00_init_database.sql

\echo 'Step 2/10: Creating users tables...'
\i 01_users.sql

\echo 'Step 3/10: Creating sessions tables...'
\i 02_sessions.sql

\echo 'Step 4/10: Creating files tables...'
\i 03_files.sql

\echo 'Step 5/10: Creating transactions tables...'
\i 04_transactions.sql

\echo 'Step 6/10: Creating security tables...'
\i 05_security_logs.sql

\echo 'Step 7/10: Creating database functions...'
\i 06_functions.sql

\echo 'Step 8/10: Creating database triggers...'
\i 07_triggers.sql

\echo 'Step 9/10: Creating database views...'
\i 08_views.sql

\echo 'Step 10/10: Loading seed data...'
\i 09_seed_data.sql

\echo '================================================'
\echo 'Database Rebuild Complete!'
\echo '================================================'
\echo 'Database: keybridge'
\echo 'Extensions: uuid-ossp, pgcrypto'
\echo 'Tables: 11 core tables created'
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
