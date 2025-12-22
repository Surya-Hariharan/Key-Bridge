-- ================================================
-- TRANSACTIONS TABLE
-- Session activity tracking and audit trail
-- ================================================
-- Version: 2.0
-- Description: Track all session-related transactions and state changes
-- ================================================

CREATE TABLE transactions (
    -- Primary Key
    transaction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Session Association
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Transaction Details
    transaction_type VARCHAR(50) NOT NULL,  -- e.g., 'SESSION_CREATED', 'FILE_UPLOADED', 'FILE_DOWNLOADED'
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

-- Audit Log Table (comprehensive event logging)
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
    CONSTRAINT audit_logs_status_valid CHECK (status IN ('SUCCESS', 'FAILURE', 'PENDING', 'ERROR'))
);

-- Indexes for performance
CREATE INDEX idx_transactions_session_id ON transactions(session_id);
CREATE INDEX idx_transactions_user_id ON transactions(user_id);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_status ON transactions(status);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);
CREATE INDEX idx_transactions_active ON transactions(status, created_at DESC) WHERE status = 'IN_PROGRESS';

CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource_type ON audit_logs(resource_type);
CREATE INDEX idx_audit_logs_resource_id ON audit_logs(resource_id);
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_session_id ON audit_logs(session_id);
CREATE INDEX idx_audit_logs_status ON audit_logs(status);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_metadata ON audit_logs USING GIN(metadata);

-- Comments
COMMENT ON TABLE transactions IS 'Transaction tracking for session activities';
COMMENT ON COLUMN transactions.transaction_type IS 'Type of transaction: SESSION_CREATED, FILE_UPLOADED, FILE_DOWNLOADED, etc.';
COMMENT ON COLUMN transactions.status IS 'Transaction status: IN_PROGRESS, COMPLETED, or FAILED';
COMMENT ON COLUMN transactions.metadata IS 'JSON data containing additional transaction context';
COMMENT ON COLUMN transactions.duration_ms IS 'Transaction duration in milliseconds';

COMMENT ON TABLE audit_logs IS 'Comprehensive audit trail for all system actions';
COMMENT ON COLUMN audit_logs.action IS 'Action performed: LOGIN, LOGOUT, FILE_UPLOAD, etc.';
COMMENT ON COLUMN audit_logs.resource_type IS 'Type of resource affected: user, session, file, etc.';
COMMENT ON COLUMN audit_logs.metadata IS 'JSON data with additional audit context';
