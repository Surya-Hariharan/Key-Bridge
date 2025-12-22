-- ================================================
-- DATABASE FUNCTIONS
-- Utility functions for business logic
-- ================================================
-- Version: 2.0
-- Description: PostgreSQL functions for common operations
-- ================================================

-- Function: Check if session crypto is ready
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

-- Function: Update user status
CREATE OR REPLACE FUNCTION update_user_status(p_user_id UUID, p_status user_status)
RETURNS VOID AS $$
BEGIN
    UPDATE users
    SET status = p_status,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = p_user_id;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION update_user_status IS 'Update user online/offline status';

-- Function: Expire old sessions
CREATE OR REPLACE FUNCTION expire_old_sessions()
RETURNS INTEGER AS $$
DECLARE
    expired_count INTEGER;
BEGIN
    WITH expired AS (
        UPDATE sessions
        SET status = 'EXPIRED',
            updated_at = CURRENT_TIMESTAMP
        WHERE status IN ('PENDING', 'ACTIVE')
        AND expires_at < CURRENT_TIMESTAMP
        RETURNING session_id
    )
    SELECT COUNT(*) INTO expired_count FROM expired;
    
    RETURN expired_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION expire_old_sessions IS 'Expire sessions past their expiry time';

-- Function: Clean up old OTP codes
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

-- Function: Get user session count
CREATE OR REPLACE FUNCTION get_user_session_count(p_user_id UUID)
RETURNS TABLE(
    total_sessions BIGINT,
    active_sessions BIGINT,
    completed_sessions BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COUNT(*)::BIGINT AS total_sessions,
        COUNT(*) FILTER (WHERE status IN ('PENDING', 'ACTIVE'))::BIGINT AS active_sessions,
        COUNT(*) FILTER (WHERE status = 'COMPLETED')::BIGINT AS completed_sessions
    FROM sessions
    WHERE sender_id = p_user_id OR receiver_id = p_user_id;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION get_user_session_count IS 'Get session statistics for a user';

-- Function: Log security event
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

COMMENT ON FUNCTION log_security_event IS 'Create a new security log entry';

-- Function: Get session security risk level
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

COMMENT ON FUNCTION get_session_risk_level IS 'Get MITM risk level for a session based on key exchange method';
