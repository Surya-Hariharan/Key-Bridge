-- ================================================
-- ACID COMPLIANCE ENHANCEMENTS
-- ================================================
-- Description: Additional database functions and policies to ensure ACID properties
-- ATOMICITY: Transactions commit together or rollback together
-- CONSISTENCY: Database always in valid state via constraints
-- ISOLATION: Concurrent transactions don't interfere
-- DURABILITY: Committed data persists permanently
-- ================================================
-- Version: 2.0 (Cleaned - removed redundant constraints)
-- Date: 2026-01-27
-- ================================================

-- ================================================
-- CONSISTENCY: Additional Data Integrity Constraints
-- ================================================
-- Note: Most constraints already defined in earlier SQL files
-- Only adding new ones here

-- Users Table: Additional consistency checks (only new constraints)
ALTER TABLE users
    ADD CONSTRAINT IF NOT EXISTS users_password_hash_not_empty CHECK (LENGTH(password_hash) >= 60),
    ADD CONSTRAINT IF NOT EXISTS users_created_before_updated CHECK (created_at <= updated_at),
    ADD CONSTRAINT IF NOT EXISTS users_login_after_creation CHECK (last_login_at IS NULL OR last_login_at >= created_at);

-- Sessions Table: Additional checks (only new ones not in 03_create_session_tables.sql)
ALTER TABLE sessions
    ADD CONSTRAINT IF NOT EXISTS sessions_activated_after_created CHECK (activated_at IS NULL OR activated_at >= created_at),
    ADD CONSTRAINT IF NOT EXISTS sessions_completed_after_activated CHECK (completed_at IS NULL OR activated_at IS NULL OR completed_at >= activated_at),
    ADD CONSTRAINT IF NOT EXISTS sessions_valid_status_transition CHECK (
        (status = 'PENDING' AND activated_at IS NULL) OR
        (status = 'ACTIVE' AND activated_at IS NOT NULL) OR
        (status IN ('COMPLETED', 'FAILED', 'EXPIRED', 'SUSPENDED'))
    );

-- ================================================
-- ISOLATION: Row-Level Locking Functions
-- ================================================

CREATE OR REPLACE FUNCTION acquire_session_lock(p_session_id UUID)
RETURNS sessions AS $$
DECLARE
    v_session sessions%ROWTYPE;
BEGIN
    SELECT * INTO v_session
    FROM sessions
    WHERE session_id = p_session_id
    FOR UPDATE;
    
    RETURN v_session;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION acquire_session_lock IS 'Isolation: Acquire exclusive lock on session row to prevent concurrent modifications';

CREATE OR REPLACE FUNCTION acquire_user_lock(p_user_id UUID)
RETURNS users AS $$
DECLARE
    v_user users%ROWTYPE;
BEGIN
    SELECT * INTO v_user
    FROM users
    WHERE id = p_user_id
    FOR UPDATE;
    
    RETURN v_user;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION acquire_user_lock IS 'Isolation: Acquire exclusive lock on user row to prevent race conditions';

-- ================================================
-- CONSISTENCY: Triggers for Automatic Updates
-- ================================================

-- Trigger: Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS users_updated_at_trigger ON users;
CREATE TRIGGER users_updated_at_trigger
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS sessions_updated_at_trigger ON sessions;
CREATE TRIGGER sessions_updated_at_trigger
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger: Prevent status changes to completed sessions
CREATE OR REPLACE FUNCTION prevent_completed_session_modification()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status = 'COMPLETED' AND NEW.status != 'COMPLETED' THEN
        RAISE EXCEPTION 'Cannot modify completed session status. Session ID: %', OLD.session_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS prevent_completed_session_modification_trigger ON sessions;
CREATE TRIGGER prevent_completed_session_modification_trigger
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION prevent_completed_session_modification();

-- Trigger: Auto-expire sessions
CREATE OR REPLACE FUNCTION auto_expire_sessions()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.expires_at < CURRENT_TIMESTAMP AND NEW.status IN ('PENDING', 'ACTIVE') THEN
        NEW.status = 'EXPIRED';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS auto_expire_sessions_trigger ON sessions;
CREATE TRIGGER auto_expire_sessions_trigger
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION auto_expire_sessions();

-- Trigger: Validate email format on insert/update
CREATE OR REPLACE FUNCTION validate_email_format()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.email !~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$' THEN
        RAISE EXCEPTION 'Invalid email format: %', NEW.email;
    END IF;
    
    NEW.email = LOWER(NEW.email);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS validate_email_format_trigger ON users;
CREATE TRIGGER validate_email_format_trigger
    BEFORE INSERT OR UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION validate_email_format();

-- ================================================
-- ISOLATION: Advisory Locks for Critical Sections
-- ================================================

CREATE OR REPLACE FUNCTION acquire_user_advisory_lock(p_user_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN pg_try_advisory_lock(hashtext(p_user_id::TEXT));
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION acquire_user_advisory_lock IS 'Isolation: acquire advisory lock for critical user operations';

CREATE OR REPLACE FUNCTION release_user_advisory_lock(p_user_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN pg_advisory_unlock(hashtext(p_user_id::TEXT));
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION release_user_advisory_lock IS 'Isolation: release advisory lock after critical operation';

-- ================================================
-- ATOMICITY: Stored Procedure for Atomic Session Completion
-- ================================================

CREATE OR REPLACE FUNCTION complete_session_atomic(
    p_session_id UUID,
    p_user_id UUID
)
RETURNS TABLE(success BOOLEAN, message TEXT) AS $$
DECLARE
    v_session sessions%ROWTYPE;
    v_file_count INTEGER;
BEGIN
    SELECT * INTO v_session
    FROM sessions
    WHERE session_id = p_session_id
    FOR UPDATE;
    
    IF NOT FOUND THEN
        RETURN QUERY SELECT FALSE, 'Session not found'::TEXT;
        RETURN;
    END IF;
    
    IF v_session.receiver_id != p_user_id THEN
        RETURN QUERY SELECT FALSE, 'Unauthorized: only receiver can complete session'::TEXT;
        RETURN;
    END IF;
    
    IF v_session.status != 'ACTIVE' THEN
        RETURN QUERY SELECT FALSE, format('Cannot complete %s session', v_session.status)::TEXT;
        RETURN;
    END IF;
    
    UPDATE sessions
    SET 
        status = 'COMPLETED',
        completed_at = CURRENT_TIMESTAMP
    WHERE session_id = p_session_id;
    
    SELECT COUNT(*) INTO v_file_count
    FROM files
    WHERE session_id = p_session_id;
    
    INSERT INTO audit_logs (
        action, resource_type, resource_id, user_id, 
        details, created_at, ip_address
    ) VALUES (
        'SESSION_COMPLETED', 'session', p_session_id::TEXT, p_user_id,
        jsonb_build_object('file_count', v_file_count),
        CURRENT_TIMESTAMP, NULL
    );
    
    RETURN QUERY SELECT TRUE, 'Session completed successfully'::TEXT;
    
EXCEPTION
    WHEN OTHERS THEN
        RETURN QUERY SELECT FALSE, format('Error completing session: %s', SQLERRM)::TEXT;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION complete_session_atomic IS 'Atomicity: complete session with all related operations in single transaction';

-- ================================================
-- CONSISTENCY: Referential Integrity Validation
-- ================================================

CREATE OR REPLACE FUNCTION validate_database_consistency()
RETURNS TABLE(check_name TEXT, status TEXT, details TEXT) AS $$
BEGIN
    -- Check 1: Orphaned sessions
    RETURN QUERY
    SELECT 
        'Orphaned Sessions'::TEXT,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        COUNT(*)::TEXT
    FROM sessions s
    LEFT JOIN users u1 ON s.sender_id = u1.id
    LEFT JOIN users u2 ON s.receiver_id = u2.id
    WHERE (s.sender_id IS NOT NULL AND u1.id IS NULL)
       OR (s.receiver_id IS NOT NULL AND u2.id IS NULL);
    
    -- Check 2: Invalid status transitions
    RETURN QUERY
    SELECT 
        'Invalid Status Transitions'::TEXT,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        COUNT(*)::TEXT
    FROM sessions
    WHERE (status = 'ACTIVE' AND activated_at IS NULL)
       OR (status = 'COMPLETED' AND completed_at IS NULL)
       OR (completed_at IS NOT NULL AND completed_at < activated_at);
    
    -- Check 3: Orphaned files
    RETURN QUERY
    SELECT 
        'Orphaned Files'::TEXT,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        COUNT(*)::TEXT
    FROM files f
    LEFT JOIN sessions s ON f.session_id = s.session_id
    WHERE s.session_id IS NULL;
    
    -- Check 4: Expired active sessions
    RETURN QUERY
    SELECT 
        'Expired Active Sessions'::TEXT,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'WARN' END::TEXT,
        COUNT(*)::TEXT
    FROM sessions
    WHERE status IN ('PENDING', 'ACTIVE')
      AND expires_at < CURRENT_TIMESTAMP;
    
    RETURN;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION validate_database_consistency IS 'Consistency: validate database integrity and relationships';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'ACID compliance enhancements applied: functions, triggers, and advisory locks';
END $$;
