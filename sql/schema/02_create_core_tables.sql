-- ================================================
-- CORE TABLES: USERS & AUTHENTICATION
-- ================================================
-- Description: User accounts, authentication, and profile management
-- Version: 5.0
-- Author: KeyBridge Team
-- Date: 2026-01-28
-- ================================================

-- ================================================
-- USERS TABLE
-- ================================================
DROP TABLE IF EXISTS users CASCADE;

CREATE TABLE users (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Authentication
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    
    -- Profile Information
    name VARCHAR(255),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    profile_picture_url TEXT,
    
    -- Access Control
    role user_role DEFAULT 'NORMAL_USER' NOT NULL,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    email_verified BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Status
    status user_status DEFAULT 'OFFLINE' NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    last_login_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT users_email_lowercase CHECK (email = LOWER(email)),
    CONSTRAINT users_email_format CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT users_first_name_not_empty CHECK (first_name IS NULL OR LENGTH(TRIM(first_name)) > 0),
    CONSTRAINT users_last_name_not_empty CHECK (last_name IS NULL OR LENGTH(TRIM(last_name)) > 0)
);

COMMENT ON TABLE users IS 'User accounts with role-based access control and profile information';
COMMENT ON COLUMN users.id IS 'Unique user identifier (UUID)';
COMMENT ON COLUMN users.email IS 'Unique email address (lowercase, Gmail-only enforced at application layer)';
COMMENT ON COLUMN users.password_hash IS 'Argon2id hashed password (time_cost=3, memory_cost=65536, parallelism=4)';
COMMENT ON COLUMN users.role IS 'User role: ADMIN (full access) or NORMAL_USER (standard access)';
COMMENT ON COLUMN users.is_active IS 'Whether user account is active (soft delete flag)';
COMMENT ON COLUMN users.email_verified IS 'Whether user has verified email via OTP';
COMMENT ON COLUMN users.status IS 'Current online presence: ONLINE, OFFLINE, or AWAY';
COMMENT ON COLUMN users.profile_picture_url IS 'URL/path to profile picture (uploaded or Gmail avatar)';
COMMENT ON COLUMN users.first_name IS 'First name for personalization and avatar initials';
COMMENT ON COLUMN users.last_name IS 'Last name for avatar initials';

-- ================================================
-- PENDING REGISTRATIONS TABLE
-- ================================================
DROP TABLE IF EXISTS pending_registrations CASCADE;

CREATE TABLE pending_registrations (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- User Data (to be moved to users table after verification)
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name VARCHAR(255),
    role user_role DEFAULT 'NORMAL_USER' NOT NULL,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Constraints
    CONSTRAINT pending_registrations_email_lowercase CHECK (email = LOWER(email)),
    CONSTRAINT pending_registrations_email_format CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT pending_registrations_expires_after_created CHECK (expires_at > created_at)
);

COMMENT ON TABLE pending_registrations IS 'Temporary storage for user registrations pending OTP email verification (expires after 24 hours)';
COMMENT ON COLUMN pending_registrations.id IS 'Unique pending registration identifier (UUID)';
COMMENT ON COLUMN pending_registrations.email IS 'Email address for pending registration (lowercase, Gmail-only enforced at application layer)';
COMMENT ON COLUMN pending_registrations.password_hash IS 'Argon2id hashed password (will be moved to users table after verification)';
COMMENT ON COLUMN pending_registrations.name IS 'User full name (optional)';
COMMENT ON COLUMN pending_registrations.role IS 'User role: ADMIN or NORMAL_USER';
COMMENT ON COLUMN pending_registrations.expires_at IS 'Expiration time for pending registration (typically 24 hours from creation)';

-- ================================================
-- OTP CODES TABLE
-- ================================================
DROP TABLE IF EXISTS otp_codes CASCADE;

CREATE TABLE otp_codes (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- User Association
    email VARCHAR(255) NOT NULL,
    
    -- OTP Details
    code CHAR(6) NOT NULL,
    purpose VARCHAR(50) DEFAULT 'EMAIL_VERIFICATION' NOT NULL,
    
    -- Verification
    verified BOOLEAN DEFAULT FALSE NOT NULL,
    attempts INTEGER DEFAULT 0 NOT NULL,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    verified_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT otp_codes_email_lowercase CHECK (email = LOWER(email)),
    CONSTRAINT otp_codes_code_format CHECK (code ~ '^[0-9]{6}$'),
    CONSTRAINT otp_codes_expires_after_created CHECK (expires_at > created_at),
    CONSTRAINT otp_codes_attempts_positive CHECK (attempts >= 0),
    CONSTRAINT otp_codes_attempts_limit CHECK (attempts <= 5)
);

COMMENT ON TABLE otp_codes IS 'One-time passwords for email verification during registration';
COMMENT ON COLUMN otp_codes.code IS '6-digit numeric OTP code';
COMMENT ON COLUMN otp_codes.purpose IS 'OTP purpose: EMAIL_VERIFICATION, PASSWORD_RESET, etc.';
COMMENT ON COLUMN otp_codes.attempts IS 'Number of verification attempts (max 5)';
COMMENT ON COLUMN otp_codes.expires_at IS 'OTP expiration time (typically 10 minutes from creation)';

-- ================================================
-- REFRESH TOKENS TABLE
-- ================================================
DROP TABLE IF EXISTS refresh_tokens CASCADE;

CREATE TABLE refresh_tokens (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- User Association
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Token Details
    token TEXT UNIQUE NOT NULL,
    
    -- Revocation
    revoked BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Constraints
    CONSTRAINT refresh_tokens_expires_after_created CHECK (expires_at > created_at)
);

COMMENT ON TABLE refresh_tokens IS 'JWT refresh tokens for session management';
COMMENT ON COLUMN refresh_tokens.token IS 'Unique refresh token string (hashed in production)';
COMMENT ON COLUMN refresh_tokens.revoked IS 'Whether token has been revoked/invalidated';
COMMENT ON COLUMN refresh_tokens.expires_at IS 'Token expiration time (typically 7 days)';

-- ================================================
-- PROFILE PICTURES TABLE
-- ================================================
DROP TABLE IF EXISTS profile_pictures CASCADE;

CREATE TABLE profile_pictures (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- User Association
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- File Details
    file_path TEXT NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    
    -- Status
    is_current BOOLEAN DEFAULT TRUE NOT NULL,
    
    -- Timing
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT profile_pictures_file_size_positive CHECK (file_size > 0),
    CONSTRAINT profile_pictures_file_size_limit CHECK (file_size <= 5242880) -- 5MB max
);

COMMENT ON TABLE profile_pictures IS 'Uploaded profile picture metadata (tracks upload history)';
COMMENT ON COLUMN profile_pictures.file_path IS 'Server file path to stored image';
COMMENT ON COLUMN profile_pictures.file_size IS 'File size in bytes (max 5MB)';
COMMENT ON COLUMN profile_pictures.is_current IS 'Whether this is the active profile picture';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Core tables created: users, pending_registrations, otp_codes, refresh_tokens, profile_pictures';
END $$;
