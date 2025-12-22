-- ================================================
-- DATABASE TRIGGERS
-- Automatic timestamp updates and event handling
-- ================================================
-- Version: 2.0
-- Description: Triggers for data consistency and automation
-- ================================================

-- Generic trigger function for updating updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply updated_at trigger to tables
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_sessions_updated_at
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_transactions_updated_at
    BEFORE UPDATE ON transactions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_dh_keys_updated_at
    BEFORE UPDATE ON dh_keys
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger: Update user last_login_at on status change to ONLINE
CREATE OR REPLACE FUNCTION update_last_login()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'ONLINE' AND (OLD.status IS NULL OR OLD.status != 'ONLINE') THEN
        NEW.last_login_at = CURRENT_TIMESTAMP;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_last_login
    BEFORE UPDATE ON users
    FOR EACH ROW
    WHEN (NEW.status = 'ONLINE')
    EXECUTE FUNCTION update_last_login();

-- Trigger: Auto-complete transaction on session completion
CREATE OR REPLACE FUNCTION auto_complete_transaction()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status IN ('COMPLETED', 'FAILED', 'EXPIRED') AND OLD.status NOT IN ('COMPLETED', 'FAILED', 'EXPIRED') THEN
        UPDATE transactions
        SET status = 'COMPLETED',
            completed_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE session_id = NEW.session_id
        AND status = 'IN_PROGRESS';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_auto_complete_transaction
    AFTER UPDATE ON sessions
    FOR EACH ROW
    WHEN (NEW.status IN ('COMPLETED', 'FAILED', 'EXPIRED'))
    EXECUTE FUNCTION auto_complete_transaction();

-- Trigger: Log security event on VRH validation failure
CREATE OR REPLACE FUNCTION log_vrh_failure()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.validation_attempts > OLD.validation_attempts AND NEW.validated_at IS NULL THEN
        -- Log potential MITM attempt
        INSERT INTO security_logs (
            event_type,
            severity,
            title,
            description,
            session_id,
            details
        ) VALUES (
            'VRH_FAILURE',
            CASE 
                WHEN NEW.validation_attempts >= 3 THEN 'HIGH'
                WHEN NEW.validation_attempts >= 2 THEN 'MEDIUM'
                ELSE 'LOW'
            END,
            'VRH Validation Failed',
            'Variable Round Hash validation failed for session',
            NEW.session_id,
            jsonb_build_object(
                'attempts', NEW.validation_attempts,
                'rounds', NEW.rounds
            )
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_log_vrh_failure
    AFTER UPDATE ON vrh_records
    FOR EACH ROW
    WHEN (NEW.validation_attempts > OLD.validation_attempts AND NEW.validated_at IS NULL)
    EXECUTE FUNCTION log_vrh_failure();

-- Trigger: Prevent admin user deletion
CREATE OR REPLACE FUNCTION prevent_admin_deletion()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.role = 'ADMIN' THEN
        RAISE EXCEPTION 'Cannot delete admin users directly. Transfer admin role first or use special procedure.';
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_prevent_admin_deletion
    BEFORE DELETE ON users
    FOR EACH ROW
    WHEN (OLD.role = 'ADMIN')
    EXECUTE FUNCTION prevent_admin_deletion();

-- Trigger: Validate download limits
CREATE OR REPLACE FUNCTION validate_download_limit()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.max_downloads != -1 AND NEW.download_count > NEW.max_downloads THEN
        RAISE EXCEPTION 'Download count cannot exceed max_downloads limit';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_validate_file_download_limit
    BEFORE UPDATE ON files
    FOR EACH ROW
    WHEN (NEW.download_count <> OLD.download_count)
    EXECUTE FUNCTION validate_download_limit();

CREATE TRIGGER trigger_validate_session_download_limit
    BEFORE UPDATE ON sessions
    FOR EACH ROW
    WHEN (NEW.download_count <> OLD.download_count)
    EXECUTE FUNCTION validate_download_limit();

-- Comments
COMMENT ON FUNCTION update_updated_at_column IS 'Generic trigger function to update updated_at timestamp';
COMMENT ON FUNCTION update_last_login IS 'Update last_login_at when user status changes to ONLINE';
COMMENT ON FUNCTION auto_complete_transaction IS 'Mark transactions as completed when session ends';
COMMENT ON FUNCTION log_vrh_failure IS 'Log security event when VRH validation fails';
COMMENT ON FUNCTION prevent_admin_deletion IS 'Prevent accidental deletion of admin accounts';
COMMENT ON FUNCTION validate_download_limit IS 'Ensure download counts do not exceed limits';
