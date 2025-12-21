-- ================================================
-- Sessions Table
-- Secure File Transfer Sessions
-- ================================================
-- Version: 1.0
-- Description: End-to-end encrypted file sharing sessions
-- ================================================

CREATE TABLE sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- User References
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Contact Information
    sender_email VARCHAR(255),
    receiver_email VARCHAR(255) NOT NULL,
    
    -- Session Details
    status session_status DEFAULT 'PENDING' NOT NULL,
    message TEXT,
    
    -- File Information (legacy single file fields - kept for backward compatibility)
    file_name VARCHAR(500),
    file_size BIGINT,
    encrypted_key TEXT,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    activated_at TIMESTAMP WITH TIME ZONE,
    suspended_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    
    -- Additional Data
    suspension_reason TEXT,
    metadata JSONB DEFAULT '{}'::JSONB NOT NULL,
    
    -- Constraints
    CONSTRAINT sessions_sender_email_lower_check CHECK (sender_email IS NULL OR sender_email = LOWER(sender_email)),
    CONSTRAINT sessions_receiver_email_lower_check CHECK (receiver_email = LOWER(receiver_email)),
    CONSTRAINT sessions_receiver_email_format_check CHECK (receiver_email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT sessions_expiry_after_created CHECK (expires_at > created_at),
    CONSTRAINT sessions_file_size_positive CHECK (file_size IS NULL OR file_size > 0),
    CONSTRAINT sessions_message_not_empty CHECK (message IS NULL OR LENGTH(TRIM(message)) > 0)
);

-- Indexes for Performance
CREATE INDEX idx_sessions_sender_id ON sessions(sender_id);
CREATE INDEX idx_sessions_receiver_id ON sessions(receiver_id);
CREATE INDEX idx_sessions_sender_email ON sessions(sender_email);
CREATE INDEX idx_sessions_receiver_email ON sessions(receiver_email);
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at);
CREATE INDEX idx_sessions_created_at ON sessions(created_at);
CREATE INDEX idx_sessions_metadata ON sessions USING GIN (metadata);

-- Composite Indexes for Common Queries
CREATE INDEX idx_sessions_status_expires ON sessions(status, expires_at) 
    WHERE status IN ('PENDING', 'ACTIVE');
CREATE INDEX idx_sessions_sender_status ON sessions(sender_id, status);
CREATE INDEX idx_sessions_receiver_status ON sessions(receiver_email, status);

-- Comments
COMMENT ON TABLE sessions IS 'Secure file transfer sessions with end-to-end encryption';
COMMENT ON COLUMN sessions.session_id IS 'Unique session identifier (UUID v4)';
COMMENT ON COLUMN sessions.sender_email IS 'Sender email address for display in notifications';
COMMENT ON COLUMN sessions.receiver_email IS 'Receiver email address (required, normalized to lowercase)';
COMMENT ON COLUMN sessions.message IS 'Optional message from sender to receiver';
COMMENT ON COLUMN sessions.encrypted_key IS 'Encrypted symmetric key for file decryption (legacy single file)';
COMMENT ON COLUMN sessions.metadata IS 'JSON metadata: {files: [{name, size, encrypted_key, ...}], key_share: "...", ...}';
COMMENT ON COLUMN sessions.expires_at IS 'Session expiration timestamp (auto-expire after this time)';
COMMENT ON COLUMN sessions.suspension_reason IS 'Reason for session suspension (admin notes)';
