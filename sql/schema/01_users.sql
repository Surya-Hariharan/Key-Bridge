-- ================================================
-- USERS TABLE
-- User authentication and management
-- ================================================
-- Version: 2.0
-- Description: Core user accounts with role-based access control
-- ================================================

CREATE TABLE users (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Authentication
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    
    -- Profile
    name VARCHAR(255),
    role user_role DEFAULT 'NORMAL_USER' NOT NULL,
    
    -- Status
    status user_status DEFAULT 'OFFLINE' NOT NULL,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    email_verified BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    last_login_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT users_email_lowercase CHECK (email = LOWER(email)),
    CONSTRAINT users_email_format CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT users_name_not_empty CHECK (name IS NULL OR LENGTH(TRIM(name)) > 0)
);

-- OTP (One-Time Password) Table for email verification
CREATE TABLE otp_codes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL,
    otp_code CHAR(6) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    verified BOOLEAN DEFAULT FALSE NOT NULL,
    attempts INTEGER DEFAULT 0 NOT NULL,
    verified_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT otp_codes_email_lowercase CHECK (email = LOWER(email)),
    CONSTRAINT otp_codes_otp_format CHECK (otp_code ~ '^[0-9]{6}$'),
    CONSTRAINT otp_codes_expires_after_created CHECK (expires_at > created_at),
    CONSTRAINT otp_codes_attempts_positive CHECK (attempts >= 0)
);

-- Refresh Tokens Table for JWT authentication
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token TEXT UNIQUE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    revoked BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Constraints
    CONSTRAINT refresh_tokens_expires_after_created CHECK (expires_at > created_at)
);

-- Indexes for performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_users_is_active ON users(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_users_email_verified ON users(email_verified);
CREATE INDEX idx_users_created_at ON users(created_at DESC);
CREATE INDEX idx_users_last_login_at ON users(last_login_at DESC);

CREATE INDEX idx_otp_codes_email ON otp_codes(email);
CREATE INDEX idx_otp_codes_expires_at ON otp_codes(expires_at);
CREATE INDEX idx_otp_codes_verified ON otp_codes(verified) WHERE verified = FALSE;

CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
CREATE INDEX idx_refresh_tokens_expires_at ON refresh_tokens(expires_at);
CREATE INDEX idx_refresh_tokens_active ON refresh_tokens(revoked, expires_at) WHERE revoked = FALSE;

-- Comments
COMMENT ON TABLE users IS 'User accounts with authentication and profile information';
COMMENT ON COLUMN users.email IS 'Unique email address, validated at application layer with Gmail-only restriction';
COMMENT ON COLUMN users.role IS 'User role: ADMIN (full access) or NORMAL_USER (standard access)';
COMMENT ON COLUMN users.status IS 'Current online status: ONLINE, OFFLINE, or AWAY';
COMMENT ON COLUMN users.email_verified IS 'Whether user has verified their email via OTP';

COMMENT ON TABLE otp_codes IS 'One-time passwords for email verification during registration';
COMMENT ON TABLE refresh_tokens IS 'JWT refresh tokens for session management';
