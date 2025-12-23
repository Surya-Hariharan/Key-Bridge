-- ================================================
-- DATABASE TRIGGERS
-- ================================================
-- Description: Automatic timestamp updates and business logic triggers
-- Version: 3.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- TIMESTAMP UPDATE TRIGGER FUNCTION
-- ================================================

-- Generic trigger function for updating updated_at column
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION update_updated_at_column IS 'Generic function to update updated_at timestamp on row modification';

-- ================================================
-- APPLY TIMESTAMP TRIGGERS TO TABLES
-- ================================================

-- Users table
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Sessions table
CREATE TRIGGER update_sessions_updated_at
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Transactions table
CREATE TRIGGER update_transactions_updated_at
    BEFORE UPDATE ON transactions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- DH Keys table
CREATE TRIGGER update_dh_keys_updated_at
    BEFORE UPDATE ON dh_keys
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TRIGGER update_users_updated_at ON users IS 'Auto-update updated_at on user modifications';
COMMENT ON TRIGGER update_sessions_updated_at ON sessions IS 'Auto-update updated_at on session modifications';
COMMENT ON TRIGGER update_transactions_updated_at ON transactions IS 'Auto-update updated_at on transaction modifications';
COMMENT ON TRIGGER update_dh_keys_updated_at ON dh_keys IS 'Auto-update updated_at on DH key modifications';

-- ================================================
-- SESSION DELETION TRIGGER
-- ================================================

-- Archive session before deletion
CREATE TRIGGER trigger_archive_session_before_delete
    BEFORE DELETE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION archive_session_before_delete();

COMMENT ON TRIGGER trigger_archive_session_before_delete ON sessions IS 'Archive session data to deleted_sessions_archive before deletion';

-- ================================================
-- MATERIALIZED VIEW REFRESH TRIGGERS
-- ================================================

-- Trigger function for refreshing user session summary materialized view
CREATE OR REPLACE FUNCTION refresh_user_session_summary()
RETURNS TRIGGER AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY user_session_summary;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION refresh_user_session_summary IS 'Refresh user_session_summary materialized view concurrently';

-- Create triggers for automatic materialized view refresh (will be created after views are defined)
-- Note: These triggers will fail if the materialized view doesn't exist yet
-- They will be created in 07_views.sql after the view is defined

-- ================================================
-- VALIDATION TRIGGERS
-- ================================================

-- Validate session expiry time
CREATE OR REPLACE FUNCTION validate_session_expiry()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.expires_at <= NEW.created_at + INTERVAL '5 minutes' THEN
        RAISE EXCEPTION 'Session expiry must be at least 5 minutes after creation';
    END IF;
    
    IF NEW.expires_at > NEW.created_at + INTERVAL '30 days' THEN
        RAISE EXCEPTION 'Session expiry cannot exceed 30 days';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER validate_session_expiry_trigger
    BEFORE INSERT OR UPDATE OF expires_at ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION validate_session_expiry();

COMMENT ON FUNCTION validate_session_expiry IS 'Ensure session expiry is between 5 minutes and 30 days';
COMMENT ON TRIGGER validate_session_expiry_trigger ON sessions IS 'Validate session expiry time on creation/update';

-- ================================================
-- BUSINESS LOGIC TRIGGERS
-- ================================================

-- Update session status when receiver joins
CREATE OR REPLACE FUNCTION update_session_status_on_join()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.receiver_id IS NOT NULL AND OLD.receiver_id IS NULL THEN
        NEW.status := 'ACTIVE';
        NEW.activated_at := CURRENT_TIMESTAMP;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER session_status_on_join_trigger
    BEFORE UPDATE OF receiver_id ON sessions
    FOR EACH ROW
    WHEN (NEW.receiver_id IS NOT NULL AND OLD.receiver_id IS NULL)
    EXECUTE FUNCTION update_session_status_on_join();

COMMENT ON FUNCTION update_session_status_on_join IS 'Automatically set session to ACTIVE when receiver joins';
COMMENT ON TRIGGER session_status_on_join_trigger ON sessions IS 'Auto-activate session when receiver joins';

-- Update user last_login_at on status change to ONLINE
CREATE OR REPLACE FUNCTION update_last_login()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'ONLINE' AND (OLD.status IS NULL OR OLD.status != 'ONLINE') THEN
        NEW.last_login_at := CURRENT_TIMESTAMP;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_last_login_trigger
    BEFORE UPDATE OF status ON users
    FOR EACH ROW
    WHEN (NEW.status = 'ONLINE')
    EXECUTE FUNCTION update_last_login();

COMMENT ON FUNCTION update_last_login IS 'Update last_login_at timestamp when user goes ONLINE';
COMMENT ON TRIGGER update_last_login_trigger ON users IS 'Track last login time on status change to ONLINE';

-- ================================================
-- PROFILE PICTURE TRIGGERS
-- ================================================

-- Ensure only one current profile picture per user
CREATE OR REPLACE FUNCTION enforce_single_current_profile_picture()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.is_current = TRUE THEN
        -- Set all other profile pictures for this user to not current
        UPDATE profile_pictures
        SET is_current = FALSE
        WHERE user_id = NEW.user_id
          AND id != NEW.id
          AND is_current = TRUE;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER enforce_single_current_profile_picture_trigger
    AFTER INSERT OR UPDATE OF is_current ON profile_pictures
    FOR EACH ROW
    WHEN (NEW.is_current = TRUE)
    EXECUTE FUNCTION enforce_single_current_profile_picture();

COMMENT ON FUNCTION enforce_single_current_profile_picture IS 'Ensure only one current profile picture per user';
COMMENT ON TRIGGER enforce_single_current_profile_picture_trigger ON profile_pictures IS 'Enforce single current profile picture per user';

-- ================================================
-- SECURITY TRIGGERS
-- ================================================

-- Log failed OTP attempts
CREATE OR REPLACE FUNCTION log_failed_otp_attempt()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.attempts >= 5 THEN
        PERFORM log_security_event(
            'FAILED_LOGIN',
            'MEDIUM',
            'Maximum OTP attempts exceeded',
            'User exceeded 5 OTP verification attempts for email: ' || NEW.email,
            NULL,
            NULL,
            jsonb_build_object('email', NEW.email, 'attempts', NEW.attempts)
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER log_failed_otp_attempt_trigger
    AFTER UPDATE OF attempts ON otp_codes
    FOR EACH ROW
    WHEN (NEW.attempts >= 5)
    EXECUTE FUNCTION log_failed_otp_attempt();

COMMENT ON FUNCTION log_failed_otp_attempt IS 'Log security event when OTP attempts exceed limit';
COMMENT ON TRIGGER log_failed_otp_attempt_trigger ON otp_codes IS 'Track excessive OTP verification attempts';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Triggers created: 12 triggers for timestamps, validation, business logic, and security';
END $$;
