-- ================================================
-- KEYBRIDGE DATABASE INITIALIZATION
-- ================================================
-- Description: Database creation, extensions, and custom types
-- Version: 3.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- STEP 1: TERMINATE EXISTING CONNECTIONS
-- ================================================
SELECT pg_terminate_backend(pg_stat_activity.pid)
FROM pg_stat_activity
WHERE pg_stat_activity.datname = 'keybridge'
  AND pid <> pg_backend_pid();

-- ================================================
-- STEP 2: DROP AND RECREATE DATABASE
-- ================================================
DROP DATABASE IF EXISTS keybridge;
CREATE DATABASE keybridge
    WITH 
    OWNER = postgres
    ENCODING = 'UTF8'
    TEMPLATE = template0
    CONNECTION LIMIT = -1;

COMMENT ON DATABASE keybridge IS 'KeyBridge Secure File Transfer System - Production Database';

-- Connect to the new database
\c keybridge;

-- ================================================
-- STEP 3: INSTALL REQUIRED EXTENSIONS
-- ================================================

-- UUID generation functions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp"
    WITH SCHEMA public;
COMMENT ON EXTENSION "uuid-ossp" IS 'UUID generation functions (gen_random_uuid)';

-- Cryptographic functions
CREATE EXTENSION IF NOT EXISTS "pgcrypto"
    WITH SCHEMA public;
COMMENT ON EXTENSION "pgcrypto" IS 'Cryptographic functions for password hashing and encryption';

-- ================================================
-- STEP 4: CREATE CUSTOM ENUM TYPES
-- ================================================

-- User Role Type
CREATE TYPE user_role AS ENUM (
    'ADMIN',
    'NORMAL_USER'
);
COMMENT ON TYPE user_role IS 'User access level: ADMIN (full system access) or NORMAL_USER (standard user access)';

-- User Status Type
CREATE TYPE user_status AS ENUM (
    'ONLINE',
    'OFFLINE',
    'AWAY'
);
COMMENT ON TYPE user_status IS 'User online/offline status for presence tracking';

-- Session Status Type
CREATE TYPE session_status AS ENUM (
    'PENDING',      -- Session created, waiting for receiver
    'ACTIVE',       -- Both parties joined, files can be transferred
    'COMPLETED',    -- Transfer successfully completed
    'SUSPENDED',    -- Admin suspended the session
    'EXPIRED',      -- Session passed expiration time
    'FAILED'        -- Session failed due to error
);
COMMENT ON TYPE session_status IS 'Session lifecycle status: PENDING → ACTIVE → COMPLETED/EXPIRED/FAILED (or SUSPENDED by admin)';

-- Transaction Status Type
CREATE TYPE transaction_status AS ENUM (
    'IN_PROGRESS',
    'COMPLETED',
    'FAILED'
);
COMMENT ON TYPE transaction_status IS 'Transaction processing status for async operations';

-- Security Event Type
CREATE TYPE security_event_type AS ENUM (
    'FAILED_LOGIN',
    'MITM_ATTEMPT',
    'VRH_FAILURE',
    'KEY_TAMPERING',
    'UNAUTHORIZED_ACCESS',
    'SUSPICIOUS_ACTIVITY'
);
COMMENT ON TYPE security_event_type IS 'Security event classification for monitoring and alerts';

-- Key Exchange Method Type
CREATE TYPE exchange_method AS ENUM (
    'SECURE_EMAIL',  -- MITM-resistant (key hash sent via email)
    'INSECURE'       -- MITM-prone (demo mode, no out-of-band verification)
);
COMMENT ON TYPE exchange_method IS 'Diffie-Hellman key exchange method for MITM demonstration';

-- ================================================
-- INITIALIZATION COMPLETE
-- ================================================

DO $$
BEGIN
    RAISE NOTICE '================================================';
    RAISE NOTICE 'KeyBridge Database Initialized Successfully';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'Database: keybridge';
    RAISE NOTICE 'Extensions: uuid-ossp, pgcrypto';
    RAISE NOTICE 'Custom Types: 6 enum types created';
    RAISE NOTICE '================================================';
END $$;
