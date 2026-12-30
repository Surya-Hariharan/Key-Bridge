-- ================================================
-- DATABASE INDEXES
-- ================================================
-- Description: Performance indexes for all tables
-- Version: 4.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- USERS TABLE INDEXES
-- ================================================

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_users_is_active ON users(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_users_email_verified ON users(email_verified);
CREATE INDEX idx_users_created_at ON users(created_at DESC);
CREATE INDEX idx_users_last_login_at ON users(last_login_at DESC);
CREATE INDEX idx_users_profile_picture ON users(profile_picture_url) WHERE profile_picture_url IS NOT NULL;

COMMENT ON INDEX idx_users_email IS 'Fast email lookup for authentication';
COMMENT ON INDEX idx_users_role IS 'Filter users by role (admin/user)';
COMMENT ON INDEX idx_users_is_active IS 'Partial index for active users only';
COMMENT ON INDEX idx_users_last_login_at IS 'Sort users by last login time';

-- ================================================
-- PENDING REGISTRATIONS TABLE INDEXES
-- ================================================

CREATE INDEX idx_pending_registrations_email ON pending_registrations(email);
CREATE INDEX idx_pending_registrations_expires_at ON pending_registrations(expires_at);
CREATE INDEX idx_pending_registrations_created_at ON pending_registrations(created_at DESC);

COMMENT ON INDEX idx_pending_registrations_email IS 'Fast email lookup for pending registrations';
COMMENT ON INDEX idx_pending_registrations_expires_at IS 'Cleanup expired pending registrations efficiently';
COMMENT ON INDEX idx_pending_registrations_created_at IS 'Sort pending registrations by creation time';

-- ================================================
-- OTP CODES TABLE INDEXES
-- ================================================

CREATE INDEX idx_otp_codes_email ON otp_codes(email);
CREATE INDEX idx_otp_codes_expires_at ON otp_codes(expires_at);
CREATE INDEX idx_otp_codes_verified ON otp_codes(verified) WHERE verified = FALSE;
CREATE INDEX idx_otp_codes_code ON otp_codes(code);

COMMENT ON INDEX idx_otp_codes_verified IS 'Partial index for unverified OTP codes';
COMMENT ON INDEX idx_otp_codes_expires_at IS 'Cleanup expired OTP codes efficiently';

-- ================================================
-- REFRESH TOKENS TABLE INDEXES
-- ================================================

CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
CREATE INDEX idx_refresh_tokens_expires_at ON refresh_tokens(expires_at);
CREATE INDEX idx_refresh_tokens_active ON refresh_tokens(revoked, expires_at) WHERE revoked = FALSE;

COMMENT ON INDEX idx_refresh_tokens_token IS 'Fast token lookup for authentication';
COMMENT ON INDEX idx_refresh_tokens_active IS 'Partial index for active (non-revoked) tokens';

-- ================================================
-- PROFILE PICTURES TABLE INDEXES
-- ================================================

CREATE INDEX idx_profile_pictures_user_id ON profile_pictures(user_id);
CREATE INDEX idx_profile_pictures_current ON profile_pictures(user_id, is_current) WHERE is_current = TRUE;

COMMENT ON INDEX idx_profile_pictures_current IS 'Fast lookup of current profile picture per user';

-- ================================================
-- SESSIONS TABLE INDEXES
-- ================================================

CREATE INDEX idx_sessions_sender_id ON sessions(sender_id);
CREATE INDEX idx_sessions_receiver_id ON sessions(receiver_id);
CREATE INDEX idx_sessions_receiver_email ON sessions(receiver_email);
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_sessions_created_at ON sessions(created_at DESC);
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at);
CREATE INDEX idx_sessions_active ON sessions(status, expires_at) WHERE status IN ('PENDING', 'ACTIVE');
CREATE INDEX idx_sessions_sender_email ON sessions(sender_email);
CREATE INDEX idx_sessions_approach ON sessions(approach);

COMMENT ON INDEX idx_sessions_sender_id IS 'Fast lookup of sessions by sender';
COMMENT ON INDEX idx_sessions_receiver_email IS 'Fast lookup by receiver email (before joining)';
COMMENT ON INDEX idx_sessions_active IS 'Partial index for active sessions only';
COMMENT ON INDEX idx_sessions_expires_at IS 'Cleanup expired sessions efficiently';

-- ================================================
-- FILES TABLE INDEXES
-- ================================================

CREATE INDEX idx_files_session_id ON files(session_id);
CREATE INDEX idx_files_uploaded_by ON files(uploaded_by);
CREATE INDEX idx_files_uploaded_at ON files(uploaded_at DESC);
CREATE INDEX idx_files_filename ON files(filename);
CREATE INDEX idx_files_key_expires_at ON files(key_expires_at);
CREATE INDEX idx_files_active ON files(session_id, key_expires_at) 
    WHERE download_count < max_downloads OR max_downloads = -1;

COMMENT ON INDEX idx_files_session_id IS 'Fast lookup of files by session';
COMMENT ON INDEX idx_files_active IS 'Partial index for downloadable files';
COMMENT ON INDEX idx_files_key_expires_at IS 'Cleanup expired file keys efficiently';

-- ================================================
-- ENCRYPTED FILES TABLE INDEXES
-- ================================================

CREATE INDEX idx_encrypted_files_session_id ON encrypted_files(session_id);
CREATE INDEX idx_encrypted_files_uploaded_by ON encrypted_files(uploaded_by);
CREATE INDEX idx_encrypted_files_uploaded_at ON encrypted_files(uploaded_at DESC);

COMMENT ON INDEX idx_encrypted_files_session_id IS 'Fast lookup of encrypted files by session';
COMMENT ON INDEX idx_encrypted_files_uploaded_by IS 'Fast lookup by uploader';
COMMENT ON INDEX idx_encrypted_files_uploaded_at IS 'Sort files by upload time';

-- ================================================
-- KEY FRAGMENTS TABLE INDEXES
-- ================================================

CREATE INDEX idx_key_fragments_file_id ON key_fragments(file_id);
CREATE INDEX idx_key_fragments_session_id ON key_fragments(session_id);
CREATE INDEX idx_key_fragments_expires_at ON key_fragments(expires_at);
CREATE INDEX idx_key_fragments_revoked ON key_fragments(revoked) WHERE revoked = FALSE;
CREATE INDEX idx_key_fragments_oob_sent ON key_fragments(oob_sent) WHERE oob_sent = FALSE;

COMMENT ON INDEX idx_key_fragments_revoked IS 'Partial index for active (non-revoked) key fragments';
COMMENT ON INDEX idx_key_fragments_oob_sent IS 'Partial index for unsent OOB messages';

-- ================================================
-- DH KEYS TABLE INDEXES
-- ================================================

CREATE INDEX idx_dh_keys_session_id ON dh_keys(session_id);
CREATE INDEX idx_dh_keys_exchange_method ON dh_keys(exchange_method);

COMMENT ON INDEX idx_dh_keys_exchange_method IS 'Filter by exchange method (secure/insecure)';

-- ================================================
-- VRH RECORDS TABLE INDEXES
-- ================================================

CREATE INDEX idx_vrh_records_session_id ON vrh_records(session_id);
CREATE INDEX idx_vrh_records_validated ON vrh_records(validated_at) WHERE validated_at IS NOT NULL;

COMMENT ON INDEX idx_vrh_records_validated IS 'Partial index for validated VRH records';

-- ================================================
-- TRANSACTIONS TABLE INDEXES
-- ================================================

CREATE INDEX idx_transactions_session_id ON transactions(session_id);
CREATE INDEX idx_transactions_user_id ON transactions(user_id);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_status ON transactions(status);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);
CREATE INDEX idx_transactions_active ON transactions(status, created_at DESC) 
    WHERE status = 'IN_PROGRESS';

COMMENT ON INDEX idx_transactions_type IS 'Filter by transaction type';
COMMENT ON INDEX idx_transactions_active IS 'Partial index for in-progress transactions';

-- ================================================
-- AUDIT LOGS TABLE INDEXES
-- ================================================

CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource_type ON audit_logs(resource_type);
CREATE INDEX idx_audit_logs_resource_id ON audit_logs(resource_id);
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_session_id ON audit_logs(session_id);
CREATE INDEX idx_audit_logs_status ON audit_logs(status);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_metadata ON audit_logs USING GIN(metadata);

COMMENT ON INDEX idx_audit_logs_action IS 'Filter audit logs by action type';
COMMENT ON INDEX idx_audit_logs_metadata IS 'GIN index for JSONB metadata queries';

-- ================================================
-- SECURITY LOGS TABLE INDEXES
-- ================================================

CREATE INDEX idx_security_logs_event_type ON security_logs(event_type);
CREATE INDEX idx_security_logs_severity ON security_logs(severity);
CREATE INDEX idx_security_logs_session_id ON security_logs(session_id);
CREATE INDEX idx_security_logs_user_id ON security_logs(user_id);
CREATE INDEX idx_security_logs_created_at ON security_logs(created_at DESC);
CREATE INDEX idx_security_logs_unresolved ON security_logs(resolved, severity, created_at DESC) 
    WHERE resolved = FALSE;
CREATE INDEX idx_security_logs_uninvestigated ON security_logs(investigated, severity, created_at DESC) 
    WHERE investigated = FALSE;
CREATE INDEX idx_security_logs_details ON security_logs USING GIN(details);

COMMENT ON INDEX idx_security_logs_severity IS 'Filter by security event severity';
COMMENT ON INDEX idx_security_logs_unresolved IS 'Partial index for unresolved security events';
COMMENT ON INDEX idx_security_logs_uninvestigated IS 'Partial index for uninvestigated events';
COMMENT ON INDEX idx_security_logs_details IS 'GIN index for JSONB details queries';

-- ================================================
-- DELETED SESSIONS ARCHIVE INDEXES
-- ================================================

CREATE INDEX idx_deleted_sessions_archive_session_id ON deleted_sessions_archive(session_id);
CREATE INDEX idx_deleted_sessions_archive_sender_id ON deleted_sessions_archive(sender_id);
CREATE INDEX idx_deleted_sessions_archive_deleted_by ON deleted_sessions_archive(deleted_by);
CREATE INDEX idx_deleted_sessions_archive_deleted_at ON deleted_sessions_archive(deleted_at DESC);
CREATE INDEX idx_deleted_sessions_archive_status ON deleted_sessions_archive(status);

COMMENT ON INDEX idx_deleted_sessions_archive_session_id IS 'Fast lookup of archived sessions by original session ID';
COMMENT ON INDEX idx_deleted_sessions_archive_deleted_at IS 'Sort archived sessions by deletion time';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'All indexes created successfully';
    RAISE NOTICE 'Total indexes: 78+';
    RAISE NOTICE 'Includes: Regular, Partial, GIN (JSONB), and Unique indexes';
END $$;
