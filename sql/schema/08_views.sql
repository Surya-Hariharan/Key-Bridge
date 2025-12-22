-- ================================================
-- DATABASE VIEWS
-- Useful views for queries and reporting
-- ================================================
-- Version: 2.0
-- Description: Views for common data access patterns
-- ================================================

-- View: Active Sessions
CREATE OR REPLACE VIEW v_active_sessions AS
SELECT 
    s.session_id,
    s.sender_id,
    s.receiver_id,
    s.receiver_email,
    s.status,
    s.created_at,
    s.expires_at,
    sender.email AS sender_email,
    sender.name AS sender_name,
    receiver.email AS receiver_email_actual,
    receiver.name AS receiver_name,
    COUNT(f.file_id) AS file_count,
    SUM(f.file_size) AS total_file_size,
    dk.exchange_method,
    CASE 
        WHEN dk.exchange_method = 'SECURE_EMAIL' THEN 'Low Risk'
        WHEN dk.exchange_method = 'INSECURE' THEN 'High Risk (MITM Possible)'
        ELSE 'Unknown'
    END AS security_risk_level
FROM sessions s
LEFT JOIN users sender ON s.sender_id = sender.id
LEFT JOIN users receiver ON s.receiver_id = receiver.id
LEFT JOIN files f ON s.session_id = f.session_id
LEFT JOIN dh_keys dk ON s.session_id = dk.session_id
WHERE s.status IN ('PENDING', 'ACTIVE')
AND s.expires_at > CURRENT_TIMESTAMP
GROUP BY s.session_id, sender.email, sender.name, receiver.email, receiver.name, dk.exchange_method;

COMMENT ON VIEW v_active_sessions IS 'Currently active sessions with participant and file information';

-- View: User Statistics
CREATE OR REPLACE VIEW v_user_statistics AS
SELECT 
    u.id,
    u.email,
    u.name,
    u.role,
    u.status,
    u.created_at,
    u.last_login_at,
    COUNT(DISTINCT CASE WHEN s.sender_id = u.id THEN s.session_id END) AS sessions_sent,
    COUNT(DISTINCT CASE WHEN s.receiver_id = u.id THEN s.session_id END) AS sessions_received,
    COUNT(DISTINCT CASE WHEN f.uploaded_by = u.id THEN f.file_id END) AS files_uploaded,
    COALESCE(SUM(CASE WHEN f.uploaded_by = u.id THEN f.file_size END), 0) AS total_bytes_uploaded
FROM users u
LEFT JOIN sessions s ON u.id = s.sender_id OR u.id = s.receiver_id
LEFT JOIN files f ON u.id = f.uploaded_by
GROUP BY u.id, u.email, u.name, u.role, u.status, u.created_at, u.last_login_at;

COMMENT ON VIEW v_user_statistics IS 'User activity statistics including sessions and file uploads';

-- View: Key Exchange Security Audit
CREATE OR REPLACE VIEW v_key_exchange_security AS
SELECT 
    dk.id,
    dk.session_id,
    dk.exchange_method,
    dk.created_at,
    dk.updated_at,
    s.sender_id,
    s.receiver_email,
    s.status AS session_status,
    CASE 
        WHEN dk.exchange_method = 'SECURE_EMAIL' THEN 'Low Risk'
        WHEN dk.exchange_method = 'INSECURE' THEN 'High Risk (MITM Possible)'
        ELSE 'Unknown'
    END AS security_risk_level,
    (dk.public_a IS NOT NULL AND dk.public_b IS NOT NULL) AS keys_complete
FROM dh_keys dk
INNER JOIN sessions s ON dk.session_id = s.session_id;

COMMENT ON VIEW v_key_exchange_security IS 'Security audit view showing key exchange methods and risk levels';

-- View: Security Events Summary
CREATE OR REPLACE VIEW v_security_events_summary AS
SELECT 
    event_type,
    severity,
    COUNT(*) AS event_count,
    COUNT(*) FILTER (WHERE resolved = FALSE) AS unresolved_count,
    COUNT(*) FILTER (WHERE investigated = FALSE) AS uninvestigated_count,
    MAX(created_at) AS last_occurrence,
    AVG(confidence_score) AS avg_confidence
FROM security_logs
GROUP BY event_type, severity
ORDER BY severity DESC, event_count DESC;

COMMENT ON VIEW v_security_events_summary IS 'Summary of security events grouped by type and severity';

-- View: File Access Audit
CREATE OR REPLACE VIEW v_file_access_audit AS
SELECT 
    f.file_id,
    f.original_filename,
    f.session_id,
    s.sender_id,
    s.receiver_id,
    f.uploaded_at,
    f.download_count,
    f.max_downloads,
    f.last_downloaded_at,
    kf.oob_sent,
    kf.oob_accessed,
    kf.revoked,
    CASE 
        WHEN kf.revoked THEN 'Revoked'
        WHEN f.download_count >= f.max_downloads AND f.max_downloads != -1 THEN 'Download Limit Reached'
        WHEN kf.expires_at < CURRENT_TIMESTAMP THEN 'Expired'
        ELSE 'Active'
    END AS access_status
FROM files f
LEFT JOIN sessions s ON f.session_id = s.session_id
LEFT JOIN key_fragments kf ON f.file_id = kf.file_id;

COMMENT ON VIEW v_file_access_audit IS 'File access tracking with OOB delivery and revocation status';

-- View: Session Timeline
CREATE OR REPLACE VIEW v_session_timeline AS
SELECT 
    s.session_id,
    s.status,
    s.created_at,
    s.activated_at,
    s.completed_at,
    s.expires_at,
    EXTRACT(EPOCH FROM (COALESCE(s.completed_at, CURRENT_TIMESTAMP) - s.created_at))/60 AS duration_minutes,
    t.transaction_type,
    t.created_at AS transaction_time,
    t.status AS transaction_status
FROM sessions s
LEFT JOIN transactions t ON s.session_id = t.session_id
ORDER BY s.session_id, t.created_at;

COMMENT ON VIEW v_session_timeline IS 'Session lifecycle timeline with all associated transactions';
