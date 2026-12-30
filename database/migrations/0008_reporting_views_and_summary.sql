-- ================================================
-- DATABASE VIEWS & MATERIALIZED VIEWS
-- ================================================
-- Description: Views for reporting, queries, and aggregated data
-- Version: 3.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- ACTIVE SESSIONS VIEW
-- ================================================
CREATE OR REPLACE VIEW v_active_sessions AS
SELECT 
    s.session_id,
    s.sender_id,
    s.receiver_id,
    s.receiver_email,
    s.sender_email,
    s.status,
    s.approach,
    s.created_at,
    s.expires_at,
    s.activated_at,
    sender.email AS sender_email_actual,
    sender.name AS sender_name,
    receiver.email AS receiver_email_joined,
    receiver.name AS receiver_name,
    COUNT(f.file_id) AS file_count,
    COALESCE(SUM(f.file_size), 0) AS total_file_size,
    dk.exchange_method,
    CASE 
        WHEN dk.exchange_method = 'SECURE_EMAIL' THEN 'Low Risk'
        WHEN dk.exchange_method = 'INSECURE' THEN 'High Risk (MITM Possible)'
        ELSE 'Unknown'
    END AS security_risk_level,
    (dk.public_a IS NOT NULL AND dk.public_b IS NOT NULL) AS crypto_ready
FROM sessions s
LEFT JOIN users sender ON s.sender_id = sender.id
LEFT JOIN users receiver ON s.receiver_id = receiver.id
LEFT JOIN files f ON s.session_id = f.session_id
LEFT JOIN dh_keys dk ON s.session_id = dk.session_id
WHERE s.status IN ('PENDING', 'ACTIVE')
  AND s.expires_at > CURRENT_TIMESTAMP
GROUP BY 
    s.session_id, 
    sender.email, 
    sender.name, 
    receiver.email, 
    receiver.name, 
    dk.exchange_method,
    dk.public_a,
    dk.public_b;

COMMENT ON VIEW v_active_sessions IS 'Currently active sessions with participant info, file counts, and security status';

-- ================================================
-- USER STATISTICS VIEW
-- ================================================
CREATE OR REPLACE VIEW v_user_statistics AS
SELECT 
    u.id,
    u.email,
    u.name,
    u.first_name,
    u.last_name,
    u.role,
    u.status,
    u.email_verified,
    u.created_at,
    u.last_login_at,
    COUNT(DISTINCT CASE WHEN s.sender_id = u.id THEN s.session_id END) AS sessions_created,
    COUNT(DISTINCT CASE WHEN s.receiver_id = u.id THEN s.session_id END) AS sessions_received,
    COUNT(DISTINCT CASE WHEN s.sender_id = u.id AND s.status = 'COMPLETED' THEN s.session_id END) AS sessions_completed_as_sender,
    COUNT(DISTINCT CASE WHEN s.receiver_id = u.id AND s.status = 'COMPLETED' THEN s.session_id END) AS sessions_completed_as_receiver,
    COUNT(DISTINCT CASE WHEN f.uploaded_by = u.id THEN f.file_id END) AS files_uploaded,
    COALESCE(SUM(CASE WHEN f.uploaded_by = u.id THEN f.file_size END), 0) AS total_bytes_uploaded
FROM users u
LEFT JOIN sessions s ON u.id = s.sender_id OR u.id = s.receiver_id
LEFT JOIN files f ON u.id = f.uploaded_by
GROUP BY u.id, u.email, u.name, u.first_name, u.last_name, u.role, u.status, u.email_verified, u.created_at, u.last_login_at;

COMMENT ON VIEW v_user_statistics IS 'User activity statistics: sessions, files, and data transfer volumes';

-- ================================================
-- KEY EXCHANGE SECURITY AUDIT VIEW
-- ================================================
CREATE OR REPLACE VIEW v_key_exchange_security AS
SELECT 
    dk.id,
    dk.session_id,
    dk.exchange_method,
    dk.created_at,
    dk.updated_at,
    s.sender_id,
    s.receiver_id,
    s.receiver_email,
    s.status AS session_status,
    sender.email AS sender_email,
    receiver.email AS receiver_email_actual,
    CASE 
        WHEN dk.exchange_method = 'SECURE_EMAIL' THEN 'Low Risk'
        WHEN dk.exchange_method = 'INSECURE' THEN 'High Risk (MITM Possible)'
        ELSE 'Unknown'
    END AS security_risk_level,
    (dk.public_a IS NOT NULL) AS sender_key_present,
    (dk.public_b IS NOT NULL) AS receiver_key_present,
    (dk.public_a IS NOT NULL AND dk.public_b IS NOT NULL) AS keys_complete
FROM dh_keys dk
INNER JOIN sessions s ON dk.session_id = s.session_id
LEFT JOIN users sender ON s.sender_id = sender.id
LEFT JOIN users receiver ON s.receiver_id = receiver.id;

COMMENT ON VIEW v_key_exchange_security IS 'Security audit: key exchange methods, risk levels, and key completeness';

-- ================================================
-- SECURITY EVENTS SUMMARY VIEW
-- ================================================
CREATE OR REPLACE VIEW v_security_events_summary AS
SELECT 
    event_type,
    severity,
    COUNT(*) AS event_count,
    COUNT(*) FILTER (WHERE resolved = FALSE) AS unresolved_count,
    COUNT(*) FILTER (WHERE investigated = FALSE) AS uninvestigated_count,
    MAX(created_at) AS last_occurrence,
    MIN(created_at) AS first_occurrence,
    AVG(confidence_score) AS avg_confidence_score,
    COUNT(*) FILTER (WHERE auto_remediated = TRUE) AS auto_remediated_count
FROM security_logs
GROUP BY event_type, severity
ORDER BY 
    CASE severity
        WHEN 'CRITICAL' THEN 1
        WHEN 'HIGH' THEN 2
        WHEN 'MEDIUM' THEN 3
        WHEN 'LOW' THEN 4
    END,
    event_count DESC;

COMMENT ON VIEW v_security_events_summary IS 'Summary of security events grouped by type and severity with resolution status';

-- ================================================
-- FILE ACCESS AUDIT VIEW
-- ================================================
CREATE OR REPLACE VIEW v_file_access_audit AS
SELECT 
    f.file_id,
    f.filename,
    f.original_filename,
    f.file_size,
    f.content_type,
    f.session_id,
    s.sender_id,
    s.receiver_id,
    s.status AS session_status,
    f.uploaded_at,
    f.download_count,
    f.max_downloads,
    f.last_downloaded_at,
    f.key_expires_at,
    kf.oob_sent,
    kf.oob_sent_at,
    kf.oob_accessed,
    kf.oob_accessed_at,
    kf.revoked,
    kf.revoked_at,
    kf.revocation_reason,
    CASE 
        WHEN kf.revoked THEN 'Revoked'
        WHEN f.download_count >= f.max_downloads AND f.max_downloads != -1 THEN 'Download Limit Reached'
        WHEN f.key_expires_at < CURRENT_TIMESTAMP THEN 'Key Expired'
        WHEN kf.expires_at < CURRENT_TIMESTAMP THEN 'Fragment Expired'
        ELSE 'Active'
    END AS access_status
FROM files f
LEFT JOIN sessions s ON f.session_id = s.session_id
LEFT JOIN key_fragments kf ON f.file_id = kf.file_id;

COMMENT ON VIEW v_file_access_audit IS 'File access tracking with OOB delivery, download limits, and revocation status';

-- ================================================
-- SESSION TIMELINE VIEW
-- ================================================
CREATE OR REPLACE VIEW v_session_timeline AS
SELECT 
    s.session_id,
    s.status,
    s.created_at,
    s.activated_at,
    s.completed_at,
    s.expires_at,
    s.suspended_at,
    EXTRACT(EPOCH FROM (COALESCE(s.completed_at, CURRENT_TIMESTAMP) - s.created_at))/60 AS duration_minutes,
    CASE 
        WHEN s.completed_at IS NOT NULL THEN 
            EXTRACT(EPOCH FROM (s.completed_at - s.created_at))/60
        WHEN s.status IN ('PENDING', 'ACTIVE') THEN
            EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - s.created_at))/60
        ELSE NULL
    END AS session_age_minutes,
    t.transaction_id,
    t.transaction_type,
    t.created_at AS transaction_time,
    t.status AS transaction_status,
    t.duration_ms AS transaction_duration_ms
FROM sessions s
LEFT JOIN transactions t ON s.session_id = t.session_id
ORDER BY s.session_id, t.created_at;

COMMENT ON VIEW v_session_timeline IS 'Session lifecycle timeline with all associated transactions and durations';

-- ================================================
-- AUDIT TRAIL VIEW
-- ================================================
CREATE OR REPLACE VIEW v_audit_trail AS
SELECT 
    a.id AS audit_id,
    a.action,
    a.resource_type,
    a.resource_id,
    a.status,
    a.created_at,
    a.user_id,
    u.email AS user_email,
    u.name AS user_name,
    a.session_id,
    a.ip_address,
    a.metadata,
    a.error_details
FROM audit_logs a
LEFT JOIN users u ON a.user_id = u.id
ORDER BY a.created_at DESC;

COMMENT ON VIEW v_audit_trail IS 'Comprehensive audit trail with user information';

-- ================================================
-- MATERIALIZED VIEW: USER SESSION SUMMARY
-- ================================================
CREATE MATERIALIZED VIEW user_session_summary AS
SELECT 
    u.id AS user_id,
    u.email,
    u.name,
    u.role,
    COUNT(DISTINCT s.session_id) AS total_sessions,
    COUNT(DISTINCT CASE WHEN s.sender_id = u.id THEN s.session_id END) AS sessions_created,
    COUNT(DISTINCT CASE WHEN s.receiver_id = u.id THEN s.session_id END) AS sessions_received,
    COUNT(DISTINCT CASE WHEN s.status IN ('PENDING', 'ACTIVE') THEN s.session_id END) AS active_sessions,
    COUNT(DISTINCT CASE WHEN s.status = 'PENDING' THEN s.session_id END) AS pending_sessions,
    COUNT(DISTINCT CASE WHEN s.status = 'COMPLETED' THEN s.session_id END) AS completed_sessions,
    COUNT(DISTINCT f.file_id) AS total_files,
    COALESCE(SUM(f.file_size), 0) AS total_data_bytes,
    MAX(s.created_at) AS last_session_created,
    MAX(f.uploaded_at) AS last_file_uploaded
FROM users u
LEFT JOIN sessions s ON u.id = s.sender_id OR u.id = s.receiver_id
LEFT JOIN files f ON s.session_id = f.session_id
GROUP BY u.id, u.email, u.name, u.role;

-- Create unique index on materialized view for CONCURRENT refresh
CREATE UNIQUE INDEX idx_user_session_summary_user_id ON user_session_summary(user_id);

COMMENT ON MATERIALIZED VIEW user_session_summary IS 'Aggregated user session statistics (refreshed via triggers)';
COMMENT ON INDEX idx_user_session_summary_user_id IS 'Unique index required for CONCURRENT refresh';

-- ================================================
-- CREATE MATERIALIZED VIEW REFRESH TRIGGERS
-- ================================================

-- Trigger for session INSERT
CREATE TRIGGER trigger_refresh_summary_insert
    AFTER INSERT ON sessions
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_user_session_summary();

-- Trigger for session UPDATE
CREATE TRIGGER trigger_refresh_summary_update
    AFTER UPDATE ON sessions
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_user_session_summary();

-- Trigger for session DELETE
CREATE TRIGGER trigger_refresh_summary_delete
    AFTER DELETE ON sessions
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_user_session_summary();

COMMENT ON TRIGGER trigger_refresh_summary_insert ON sessions IS 'Refresh user_session_summary after session insert';
COMMENT ON TRIGGER trigger_refresh_summary_update ON sessions IS 'Refresh user_session_summary after session update';
COMMENT ON TRIGGER trigger_refresh_summary_delete ON sessions IS 'Refresh user_session_summary after session delete';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Views created: 7 regular views + 1 materialized view with auto-refresh triggers';
END $$;
