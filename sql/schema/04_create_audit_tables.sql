-- ================================================
-- AUDIT & SECURITY TABLES
-- ================================================
-- Description: Transactions, audit logs, security events, and session deletion archive
-- Version: 4.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- AUDIT LOGS TABLE
-- ================================================
DROP TABLE IF EXISTS audit_logs CASCADE;

CREATE TABLE audit_logs (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Event Details
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id UUID,
    
    -- Status
    status VARCHAR(20) DEFAULT 'SUCCESS' NOT NULL,
    
    -- User Context
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id UUID REFERENCES sessions(session_id) ON DELETE SET NULL,
    
    -- Request Context
    ip_address INET,
    user_agent TEXT,
    
    -- Additional Data
    metadata JSONB DEFAULT '{}'::JSONB,
    error_details TEXT,
    
    -- Timestamp
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT audit_logs_status_valid CHECK (status IN ('SUCCESS', 'FAILURE', 'PENDING', 'ERROR', 'UNAUTHORIZED'))
);

COMMENT ON TABLE audit_logs IS 'Comprehensive audit trail for all system actions';
COMMENT ON COLUMN audit_logs.action IS 'Action performed: LOGIN, LOGOUT, FILE_UPLOAD, etc.';
COMMENT ON COLUMN audit_logs.resource_type IS 'Resource affected: user, session, file, etc.';
COMMENT ON COLUMN audit_logs.metadata IS 'JSON additional context data';

-- ================================================
-- SECURITY LOGS TABLE
-- ================================================
DROP TABLE IF EXISTS security_logs CASCADE;

CREATE TABLE security_logs (
    -- Primary Key
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Event Classification
    event_type security_event_type NOT NULL,
    severity VARCHAR(20) DEFAULT 'MEDIUM' NOT NULL,
    
    -- Associations
    session_id UUID REFERENCES sessions(session_id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    affected_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Event Details
    title VARCHAR(255) NOT NULL,
    description TEXT,
    details JSONB DEFAULT '{}'::JSONB,
    
    -- Network Context
    ip_address INET,
    user_agent TEXT,
    
    -- Detection Information
    detection_method VARCHAR(100),
    confidence_score NUMERIC(5,2),
    
    -- Response Actions
    action_taken VARCHAR(100),
    auto_remediated BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Investigation
    investigated BOOLEAN DEFAULT FALSE NOT NULL,
    investigated_at TIMESTAMP WITH TIME ZONE,
    investigated_by UUID REFERENCES users(id) ON DELETE SET NULL,
    investigation_notes TEXT,
    
    -- Resolution
    resolved BOOLEAN DEFAULT FALSE NOT NULL,
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolution_notes TEXT,
    
    -- Timestamp
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT security_logs_severity_valid CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    CONSTRAINT security_logs_confidence_valid CHECK (confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 100))
);

COMMENT ON TABLE security_logs IS 'Security events, failed validations, and attack attempts';
COMMENT ON COLUMN security_logs.event_type IS 'Type: FAILED_LOGIN, MITM_ATTEMPT, VRH_FAILURE, etc.';
COMMENT ON COLUMN security_logs.severity IS 'Severity: LOW, MEDIUM, HIGH, or CRITICAL';
COMMENT ON COLUMN security_logs.confidence_score IS 'Detection confidence (0-100%)';
COMMENT ON COLUMN security_logs.auto_remediated IS 'Whether system auto-corrected the issue';

-- ================================================
-- TRANSACTIONS TABLE
-- ================================================
DROP TABLE IF EXISTS transactions CASCADE;

CREATE TABLE transactions (
    -- Primary Key
    transaction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Associations
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Transaction Details
    transaction_type VARCHAR(50) NOT NULL,
    status transaction_status DEFAULT 'IN_PROGRESS' NOT NULL,
    
    -- Context
    description TEXT,
    metadata JSONB DEFAULT '{}'::JSONB,
    
    -- Error Handling
    error_message TEXT,
    error_code VARCHAR(50),
    
    -- Network Information
    ip_address INET,
    user_agent TEXT,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    
    -- Performance
    duration_ms INTEGER,
    
    -- Constraints
    CONSTRAINT transactions_duration_positive CHECK (duration_ms IS NULL OR duration_ms >= 0)
);

COMMENT ON TABLE transactions IS 'Session activity tracking and state changes';
COMMENT ON COLUMN transactions.transaction_type IS 'Type: SESSION_CREATED, FILE_UPLOADED, FILE_DOWNLOADED, etc.';
COMMENT ON COLUMN transactions.status IS 'Status: IN_PROGRESS, COMPLETED, or FAILED';
COMMENT ON COLUMN transactions.metadata IS 'JSON context data for transaction';
COMMENT ON COLUMN transactions.duration_ms IS 'Transaction duration in milliseconds';

-- ================================================
-- DELETED SESSIONS ARCHIVE TABLE
-- ================================================
DROP TABLE IF EXISTS deleted_sessions_archive CASCADE;

CREATE TABLE deleted_sessions_archive (
    -- Archive Entry
    archive_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Original Session Data
    session_id UUID NOT NULL,
    sender_id UUID NOT NULL,
    receiver_id UUID,
    receiver_email VARCHAR(255) NOT NULL,
    sender_email VARCHAR(255),
    
    -- Session Details
    status session_status NOT NULL,
    approach VARCHAR(20),
    message TEXT,
    file_name VARCHAR(500),
    file_size BIGINT,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Deletion Context
    deleted_by UUID NOT NULL,
    deletion_reason TEXT,
    
    -- Files Archive (JSON array of file metadata)
    files_metadata JSONB DEFAULT '[]'::JSONB,
    
    -- Statistics
    total_files INTEGER DEFAULT 0,
    total_size BIGINT DEFAULT 0,
    download_count INTEGER DEFAULT 0
);

COMMENT ON TABLE deleted_sessions_archive IS 'Archive of deleted sessions for audit trail';
COMMENT ON COLUMN deleted_sessions_archive.deleted_by IS 'User ID who deleted the session';
COMMENT ON COLUMN deleted_sessions_archive.deletion_reason IS 'Reason for session deletion';
COMMENT ON COLUMN deleted_sessions_archive.files_metadata IS 'JSON array of file metadata at deletion time';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Audit tables created: audit_logs, security_logs, transactions, deleted_sessions_archive';
END $$;
