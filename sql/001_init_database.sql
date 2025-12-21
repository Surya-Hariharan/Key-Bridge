-- ================================================
-- Key-Bridge Database Initialization
-- PostgreSQL Extensions, Types, and Core Setup
-- ================================================
-- Version: 1.0
-- Description: Enable required extensions and create custom types
-- ================================================

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create user role enum (if not exists)
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_role') THEN
        CREATE TYPE user_role AS ENUM ('NORMAL_USER', 'ADMIN');
    END IF;
END $$;

-- Create session status enum (if not exists)
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'session_status') THEN
        CREATE TYPE session_status AS ENUM (
            'PENDING',      -- Session created, waiting for receiver
            'ACTIVE',       -- Both parties joined, transfer in progress
            'SUSPENDED',    -- Session paused by admin/system
            'EXPIRED',      -- Session time limit reached
            'COMPLETED',    -- Transfer successful
            'FAILED'        -- Transfer failed
        );
    END IF;
END $$;

-- Comments
COMMENT ON TYPE user_role IS 'User permission levels: NORMAL_USER (default) or ADMIN (elevated privileges)';
COMMENT ON TYPE session_status IS 'Session lifecycle states for file transfer tracking';
