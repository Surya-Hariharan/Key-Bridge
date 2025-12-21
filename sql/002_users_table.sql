-- ================================================
-- Users Table
-- Authentication and User Management
-- ================================================
-- Version: 1.0
-- Description: User accounts with role-based access control
-- ================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    password_hash TEXT NOT NULL,
    role user_role DEFAULT 'NORMAL_USER' NOT NULL,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    last_login_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT users_email_lower_check CHECK (email = LOWER(email)),
    CONSTRAINT users_email_format_check CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT users_name_not_empty CHECK (name IS NULL OR LENGTH(TRIM(name)) > 0)
);

-- Refresh Tokens Table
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

-- Indexes for Users
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_is_active ON users(is_active);
CREATE INDEX idx_users_created_at ON users(created_at);

-- Indexes for Refresh Tokens
CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
CREATE INDEX idx_refresh_tokens_expires_at ON refresh_tokens(expires_at);
CREATE INDEX idx_refresh_tokens_revoked ON refresh_tokens(revoked) WHERE revoked = FALSE;

-- Comments
COMMENT ON TABLE users IS 'Application users with authentication credentials and role-based access';
COMMENT ON TABLE refresh_tokens IS 'JWT refresh tokens for persistent session management';
COMMENT ON COLUMN users.password_hash IS 'Argon2id hashed password - NEVER store plaintext passwords';
COMMENT ON COLUMN users.email IS 'Unique user email address (normalized to lowercase)';
COMMENT ON COLUMN users.name IS 'User display name (optional)';
COMMENT ON COLUMN users.role IS 'User permission level (NORMAL_USER or ADMIN)';
COMMENT ON COLUMN users.is_active IS 'Account status flag - inactive accounts cannot login';
COMMENT ON COLUMN refresh_tokens.revoked IS 'Token revocation flag for logout/security events';
