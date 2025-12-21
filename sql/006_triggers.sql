-- ================================================
-- Database Triggers
-- Automated Actions and Data Integrity
-- ================================================
-- Version: 1.0
-- Description: Triggers for business logic automation
-- ================================================

-- ================================================
-- Trigger: Auto-update updated_at on users table
-- ================================================
CREATE TRIGGER trigger_users_updated_at 
    BEFORE UPDATE ON users
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TRIGGER trigger_users_updated_at ON users IS 'Automatically update updated_at timestamp when user record changes';

-- ================================================
-- Trigger: Validate session files on insert/update
-- ================================================
CREATE TRIGGER trigger_validate_session_files
    BEFORE INSERT OR UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION validate_session_files();

COMMENT ON TRIGGER trigger_validate_session_files ON sessions IS 'Enforce file upload limits: max 5 files, 50MB total size';

-- ================================================
-- Trigger: Log session status changes to audit
-- ================================================
CREATE TRIGGER trigger_session_status_change
    AFTER UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION log_session_status_change();

COMMENT ON TRIGGER trigger_session_status_change ON sessions IS 'Automatically log session status transitions to audit_logs';
