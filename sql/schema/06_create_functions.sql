-- ================================================
-- DATABASE FUNCTIONS & STORED PROCEDURES
-- ================================================
-- Description: Business logic functions and stored procedures
-- Version: 3.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- SESSION MANAGEMENT FUNCTIONS
-- ================================================

-- Check if session has both DH public keys
CREATE OR REPLACE FUNCTION session_crypto_ready(p_session_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM dh_keys
        WHERE session_id = p_session_id
        AND public_a IS NOT NULL
        AND public_b IS NOT NULL
    );
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION session_crypto_ready IS 'Check if both DH public keys are present for a session';

-- Get session security risk level based on key exchange method
CREATE OR REPLACE FUNCTION get_session_risk_level(p_session_id UUID)
RETURNS TEXT AS $$
DECLARE
    exchange_method_val exchange_method;
    risk_level TEXT;
BEGIN
    SELECT dk.exchange_method INTO exchange_method_val
    FROM dh_keys dk
    WHERE dk.session_id = p_session_id;
    
    IF exchange_method_val IS NULL THEN
        RETURN 'UNKNOWN';
    ELSIF exchange_method_val = 'SECURE_EMAIL' THEN
        RETURN 'LOW';
    ELSE
        RETURN 'HIGH';
    END IF;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION get_session_risk_level IS 'Get MITM risk level: LOW (secure email) or HIGH (insecure)';

-- Get user session statistics
CREATE OR REPLACE FUNCTION get_user_session_count(p_user_id UUID)
RETURNS TABLE(
    total_sessions BIGINT,
    active_sessions BIGINT,
    completed_sessions BIGINT,
    pending_sessions BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COUNT(*)::BIGINT AS total_sessions,
        COUNT(*) FILTER (WHERE status IN ('PENDING', 'ACTIVE'))::BIGINT AS active_sessions,
        COUNT(*) FILTER (WHERE status = 'COMPLETED')::BIGINT AS completed_sessions,
        COUNT(*) FILTER (WHERE status = 'PENDING')::BIGINT AS pending_sessions
    FROM sessions
    WHERE sender_id = p_user_id OR receiver_id = p_user_id;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION get_user_session_count IS 'Get comprehensive session statistics for a user';

-- ================================================
-- USER MANAGEMENT FUNCTIONS
-- ================================================

-- Update user online/offline status
CREATE OR REPLACE FUNCTION update_user_status(p_user_id UUID, p_status user_status)
RETURNS VOID AS $$
BEGIN
    UPDATE users
    SET status = p_status,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = p_user_id;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION update_user_status IS 'Update user presence status (ONLINE, OFFLINE, AWAY)';

-- ================================================
-- CLEANUP & MAINTENANCE FUNCTIONS
-- ================================================

-- Expire old sessions past expiry time
-- Changed: Sessions now move to COMPLETED instead of EXPIRED on timeout
-- This allows automatic completion on timeout while tracking completion status
CREATE OR REPLACE FUNCTION expire_old_sessions()
RETURNS INTEGER AS $$
DECLARE
    expired_count INTEGER;
BEGIN
    WITH expired AS (
        UPDATE sessions
        SET status = 'COMPLETED',
            completed_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE status IN ('PENDING', 'ACTIVE')
        AND expires_at < CURRENT_TIMESTAMP
        RETURNING session_id
    )
    SELECT COUNT(*) INTO expired_count FROM expired;
    
    RETURN expired_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION expire_old_sessions IS 'Mark expired sessions as COMPLETED and return count';

-- Cleanup old OTP codes
CREATE OR REPLACE FUNCTION cleanup_old_otps()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    WITH deleted AS (
        DELETE FROM otp_codes
        WHERE expires_at < CURRENT_TIMESTAMP - INTERVAL '24 hours'
        RETURNING id
    )
    SELECT COUNT(*) INTO deleted_count FROM deleted;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_old_otps IS 'Delete OTP codes older than 24 hours';

-- Cleanup expired key fragments
CREATE OR REPLACE FUNCTION cleanup_expired_key_fragments()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    WITH deleted AS (
        DELETE FROM key_fragments
        WHERE expires_at < CURRENT_TIMESTAMP
        RETURNING id
    )
    SELECT COUNT(*) INTO deleted_count FROM deleted;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_expired_key_fragments IS 'Delete expired key fragments';

-- Cleanup expired pending registrations
CREATE OR REPLACE FUNCTION cleanup_expired_pending_registrations()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    WITH deleted AS (
        DELETE FROM pending_registrations
        WHERE expires_at < CURRENT_TIMESTAMP
        RETURNING id
    )
    SELECT COUNT(*) INTO deleted_count FROM deleted;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_expired_pending_registrations IS 'Delete expired pending registrations (older than 24 hours)';

-- Cleanup old archived sessions
CREATE OR REPLACE FUNCTION cleanup_old_archived_sessions(p_retention_days INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM deleted_sessions_archive
    WHERE deleted_at < CURRENT_TIMESTAMP - (p_retention_days || ' days')::INTERVAL
    RETURNING * INTO deleted_count;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_old_archived_sessions IS 'Delete archived sessions older than retention period (default 90 days)';

-- ================================================
-- SECURITY FUNCTIONS
-- ================================================

-- Log security event
CREATE OR REPLACE FUNCTION log_security_event(
    p_event_type security_event_type,
    p_severity VARCHAR,
    p_title VARCHAR,
    p_description TEXT DEFAULT NULL,
    p_session_id UUID DEFAULT NULL,
    p_user_id UUID DEFAULT NULL,
    p_details JSONB DEFAULT '{}'::JSONB
)
RETURNS UUID AS $$
DECLARE
    log_id UUID;
BEGIN
    INSERT INTO security_logs (
        event_type,
        severity,
        title,
        description,
        session_id,
        user_id,
        details
    ) VALUES (
        p_event_type,
        p_severity,
        p_title,
        p_description,
        p_session_id,
        p_user_id,
        p_details
    )
    RETURNING security_logs.log_id INTO log_id;
    
    RETURN log_id;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION log_security_event IS 'Create a new security log entry and return log ID';

-- ================================================
-- SESSION DELETION PROCEDURES
-- ================================================

-- Archive session before deletion (called by trigger)
CREATE OR REPLACE FUNCTION archive_session_before_delete()
RETURNS TRIGGER AS $$
DECLARE
    v_deleted_by UUID;
    v_deletion_reason TEXT;
    v_files_metadata JSONB;
    v_total_files INTEGER;
    v_total_size BIGINT;
BEGIN
    -- Get deletion context from session variables
    BEGIN
        v_deleted_by := NULLIF(current_setting('app.current_user_id', TRUE), '')::UUID;
        v_deletion_reason := NULLIF(current_setting('app.deletion_reason', TRUE), '');
    EXCEPTION WHEN OTHERS THEN
        v_deleted_by := NULL;
        v_deletion_reason := 'System deletion';
    END;
    
    -- Gather file metadata
    SELECT 
        COALESCE(jsonb_agg(jsonb_build_object(
            'file_id', f.file_id,
            'filename', f.filename,
            'file_size', f.file_size,
            'content_type', f.content_type,
            'uploaded_at', f.uploaded_at
        )), '[]'::JSONB),
        COUNT(*),
        COALESCE(SUM(f.file_size), 0)
    INTO v_files_metadata, v_total_files, v_total_size
    FROM files f
    WHERE f.session_id = OLD.session_id;
    
    -- Insert into archive
    INSERT INTO deleted_sessions_archive (
        session_id,
        sender_id,
        receiver_id,
        receiver_email,
        sender_email,
        status,
        approach,
        message,
        file_name,
        file_size,
        created_at,
        deleted_by,
        deletion_reason,
        files_metadata,
        total_files,
        total_size,
        download_count
    ) VALUES (
        OLD.session_id,
        OLD.sender_id,
        OLD.receiver_id,
        OLD.receiver_email,
        OLD.sender_email,
        OLD.status,
        OLD.approach,
        OLD.message,
        OLD.file_name,
        OLD.file_size,
        OLD.created_at,
        v_deleted_by,
        v_deletion_reason,
        v_files_metadata,
        v_total_files,
        v_total_size,
        OLD.download_count
    );
    
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION archive_session_before_delete IS 'Archive session data before deletion (triggered automatically)';

-- Bulk delete sessions with authorization
CREATE OR REPLACE FUNCTION bulk_delete_sessions(
    p_session_ids UUID[],
    p_user_id UUID,
    p_is_admin BOOLEAN DEFAULT FALSE
)
RETURNS TABLE(session_id UUID, success BOOLEAN, error_message TEXT) AS $$
DECLARE
    v_session_id UUID;
    v_sender_id UUID;
    v_status session_status;
BEGIN
    -- Process each session
    FOREACH v_session_id IN ARRAY p_session_ids
    LOOP
        -- Get session details
        SELECT s.sender_id, s.status
        INTO v_sender_id, v_status
        FROM sessions s
        WHERE s.session_id = v_session_id;
        
        -- Check if session exists
        IF v_sender_id IS NULL THEN
            session_id := v_session_id;
            success := FALSE;
            error_message := 'Session not found';
            RETURN NEXT;
            CONTINUE;
        END IF;
        
        -- Authorization check
        IF NOT p_is_admin AND v_sender_id != p_user_id THEN
            session_id := v_session_id;
            success := FALSE;
            error_message := 'Not authorized - only sender or admin can delete';
            RETURN NEXT;
            CONTINUE;
        END IF;
        
        -- Delete session (archive trigger will fire automatically)
        BEGIN
            DELETE FROM sessions WHERE sessions.session_id = v_session_id;
            
            session_id := v_session_id;
            success := TRUE;
            error_message := NULL;
            RETURN NEXT;
        EXCEPTION WHEN OTHERS THEN
            session_id := v_session_id;
            success := FALSE;
            error_message := SQLERRM;
            RETURN NEXT;
        END;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION bulk_delete_sessions IS 'Delete multiple sessions with per-session authorization and archiving';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Functions created: 13 functions including session management, cleanup (with pending registrations), security, and deletion procedures';
END $$;
