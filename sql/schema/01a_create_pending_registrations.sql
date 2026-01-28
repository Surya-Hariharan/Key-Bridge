-- ================================================
-- PENDING REGISTRATIONS TABLE
-- ================================================
-- Description: Temporary storage for user registrations pending email verification
-- Version: 1.0
-- Author: KeyBridge Team
-- Date: 2026-01-28
-- ================================================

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

-- Index for faster email lookups
CREATE INDEX idx_pending_registrations_email ON pending_registrations(email);
CREATE INDEX idx_pending_registrations_expires_at ON pending_registrations(expires_at);

-- ================================================
-- CLEANUP FUNCTION
-- ================================================
CREATE OR REPLACE FUNCTION cleanup_expired_pending_registrations()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM pending_registrations
    WHERE expires_at < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_expired_pending_registrations IS 'Cleanup expired pending registrations (called by maintenance scheduler)';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Pending registrations table created successfully';
END $$;
