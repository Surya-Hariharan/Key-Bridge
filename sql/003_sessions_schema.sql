-- ================================================
-- Session Management Schema
-- Tables for secure file transfer sessions
-- ================================================

-- Session status enum
CREATE TYPE session_status AS ENUM (
    'PENDING',
    'ACTIVE',
    'SUSPENDED',
    'EXPIRED',
    'COMPLETED'
);

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id UUID REFERENCES users(id) ON DELETE SET NULL,
    receiver_email VARCHAR(255) NOT NULL,
    status session_status DEFAULT 'PENDING',
    file_name VARCHAR(500),
    file_size BIGINT,
    encrypted_key TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    activated_at TIMESTAMP WITH TIME ZONE,
    suspended_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    suspension_reason TEXT,
    metadata JSONB DEFAULT '{}',
    
    -- Constraints
    CONSTRAINT sessions_receiver_email_lower_check CHECK (receiver_email = LOWER(receiver_email)),
    CONSTRAINT sessions_expiry_check CHECK (expires_at > created_at)
);

-- Audit logs table
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id UUID REFERENCES sessions(session_id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(255),
    status VARCHAR(50) NOT NULL,
    ip_address INET,
    user_agent TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Index on timestamp for efficient queries
    CONSTRAINT audit_logs_action_valid CHECK (action IN (
        'SESSION_CREATED',
        'SESSION_ACCESSED',
        'SESSION_SUSPENDED',
        'SESSION_EXPIRED',
        'SESSION_COMPLETED',
        'FILE_UPLOADED',
        'FILE_DOWNLOADED',
        'UNAUTHORIZED_ACCESS',
        'USER_LOGIN',
        'USER_LOGOUT',
        'PASSWORD_CHANGED',
        'ROLE_CHANGED'
    ))
);

-- Indexes for sessions
CREATE INDEX IF NOT EXISTS idx_sessions_sender_id ON sessions(sender_id);
CREATE INDEX IF NOT EXISTS idx_sessions_receiver_id ON sessions(receiver_id);
CREATE INDEX IF NOT EXISTS idx_sessions_receiver_email ON sessions(receiver_email);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_sessions_created_at ON sessions(created_at);

-- Indexes for audit logs
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_session_id ON audit_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource_type ON audit_logs(resource_type);

-- Function to auto-expire sessions
CREATE OR REPLACE FUNCTION expire_old_sessions()
RETURNS INTEGER AS $$
DECLARE
    expired_count INTEGER;
BEGIN
    UPDATE sessions
    SET status = 'EXPIRED'
    WHERE status IN ('PENDING', 'ACTIVE')
    AND expires_at < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS expired_count = ROW_COUNT;
    RETURN expired_count;
END;
$$ LANGUAGE plpgsql;

-- Comments
COMMENT ON TABLE sessions IS 'Secure file transfer sessions between users';
COMMENT ON TABLE audit_logs IS 'Comprehensive audit trail for security events';
COMMENT ON COLUMN sessions.encrypted_key IS 'Encrypted symmetric key for file encryption';
COMMENT ON COLUMN sessions.metadata IS 'Additional session metadata (JSON)';
COMMENT ON COLUMN audit_logs.metadata IS 'Additional event context (JSON)';

-- Trigger to log session status changes
CREATE OR REPLACE FUNCTION log_session_status_change()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'UPDATE' AND OLD.status != NEW.status) THEN
        INSERT INTO audit_logs (
            user_id,
            session_id,
            action,
            resource_type,
            resource_id,
            status,
            metadata
        ) VALUES (
            NEW.sender_id,
            NEW.session_id,
            CASE NEW.status
                WHEN 'SUSPENDED' THEN 'SESSION_SUSPENDED'
                WHEN 'EXPIRED' THEN 'SESSION_EXPIRED'
                WHEN 'COMPLETED' THEN 'SESSION_COMPLETED'
                WHEN 'ACTIVE' THEN 'SESSION_ACCESSED'
                ELSE 'SESSION_CREATED'
            END,
            'session',
            NEW.session_id::TEXT,
            'SUCCESS',
            jsonb_build_object(
                'old_status', OLD.status,
                'new_status', NEW.status
            )
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER session_status_change_trigger
    AFTER UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION log_session_status_change();
