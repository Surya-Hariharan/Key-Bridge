-- ================================================
-- DATABASE INITIALIZATION
-- Drop and recreate the KeyBridge database
-- ================================================
-- Version: 2.0
-- Description: Clean database initialization
-- ================================================

-- Terminate existing connections
SELECT pg_terminate_backend(pg_stat_activity.pid)
FROM pg_stat_activity
WHERE pg_stat_activity.datname = 'keybridge'
  AND pid <> pg_backend_pid();

-- Drop and recreate database
DROP DATABASE IF EXISTS keybridge;
CREATE DATABASE keybridge;

-- Connect to the new database
\c keybridge;

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create ENUM types
CREATE TYPE user_role AS ENUM ('ADMIN', 'NORMAL_USER');
CREATE TYPE user_status AS ENUM ('ONLINE', 'OFFLINE', 'AWAY');
CREATE TYPE session_status AS ENUM ('PENDING', 'ACTIVE', 'COMPLETED', 'SUSPENDED', 'EXPIRED', 'FAILED');
CREATE TYPE transaction_status AS ENUM ('IN_PROGRESS', 'COMPLETED', 'FAILED');
CREATE TYPE security_event_type AS ENUM ('FAILED_LOGIN', 'MITM_ATTEMPT', 'VRH_FAILURE', 'KEY_TAMPERING', 'UNAUTHORIZED_ACCESS', 'SUSPICIOUS_ACTIVITY');
CREATE TYPE exchange_method AS ENUM ('SECURE_EMAIL', 'INSECURE');

-- Add comments
COMMENT ON DATABASE keybridge IS 'KeyBridge Secure File Transfer System';
COMMENT ON TYPE user_role IS 'User role: ADMIN or NORMAL_USER';
COMMENT ON TYPE user_status IS 'User online status';
COMMENT ON TYPE session_status IS 'Session lifecycle status';
COMMENT ON TYPE transaction_status IS 'Transaction processing status';
COMMENT ON TYPE security_event_type IS 'Type of security event logged';
COMMENT ON TYPE exchange_method IS 'DH key exchange method: SECURE_EMAIL (MITM-resistant) or INSECURE (MITM-prone)';
