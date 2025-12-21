-- ================================================
-- Audit Logs Table
-- Comprehensive Security and Activity Tracking
-- ================================================
-- Version: 1.0
-- Description: Immutable audit trail for all critical operations
-- ================================================

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- References
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id UUID REFERENCES sessions(session_id) ON DELETE SET NULL,
    
    -- Event Details
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(255),
    status VARCHAR(50) NOT NULL,
    
    -- Request Context
    ip_address INET,
    user_agent TEXT,
    
    -- Additional Data
    metadata JSONB DEFAULT '{}'::JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT audit_logs_action_valid CHECK (action IN (
        'SESSION_CREATED',
        'SESSION_ACCESSED',
        'SESSION_JOINED',
        'SESSION_SUSPENDED',
        'SESSION_EXPIRED',
        'SESSION_COMPLETED',
        'SESSION_FAILED',
        'FILE_UPLOADED',
        'FILE_DOWNLOADED',
        'UNAUTHORIZED_ACCESS',
        'USER_LOGIN',
        'USER_LOGOUT',
        'USER_REGISTERED',
        'PASSWORD_CHANGED',
        'ROLE_CHANGED',
        'ACCOUNT_ACTIVATED',
        'ACCOUNT_DEACTIVATED',
        'TOKEN_REFRESHED',
        'TOKEN_REVOKED'
    )),
    CONSTRAINT audit_logs_resource_type_valid CHECK (resource_type IN (
        'session',
        'user',
        'file',
        'token',
        'system'
    )),
    CONSTRAINT audit_logs_status_valid CHECK (status IN (
        'SUCCESS',
        'FAILURE',
        'WARNING',
        'INFO'
    ))
);

-- Indexes for Performance
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_session_id ON audit_logs(session_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource_type ON audit_logs(resource_type);
CREATE INDEX idx_audit_logs_status ON audit_logs(status);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);
CREATE INDEX idx_audit_logs_ip_address ON audit_logs(ip_address);
CREATE INDEX idx_audit_logs_metadata ON audit_logs USING GIN (metadata);

-- Composite Indexes for Common Queries
CREATE INDEX idx_audit_logs_user_action ON audit_logs(user_id, action);
CREATE INDEX idx_audit_logs_session_action ON audit_logs(session_id, action);
CREATE INDEX idx_audit_logs_action_status_time ON audit_logs(action, status, created_at);

-- Partitioning hint for future scalability
COMMENT ON TABLE audit_logs IS 'Immutable audit trail for security and compliance. Consider partitioning by created_at for large datasets.';

-- Comments
COMMENT ON COLUMN audit_logs.action IS 'Type of action performed (from predefined list)';
COMMENT ON COLUMN audit_logs.resource_type IS 'Type of resource affected (session, user, file, token, system)';
COMMENT ON COLUMN audit_logs.resource_id IS 'Identifier of the affected resource';
COMMENT ON COLUMN audit_logs.status IS 'Outcome of the action (SUCCESS, FAILURE, WARNING, INFO)';
COMMENT ON COLUMN audit_logs.ip_address IS 'Client IP address (for security analysis)';
COMMENT ON COLUMN audit_logs.user_agent IS 'Client user agent string (browser/app identification)';
COMMENT ON COLUMN audit_logs.metadata IS 'Additional context data in JSON format';
