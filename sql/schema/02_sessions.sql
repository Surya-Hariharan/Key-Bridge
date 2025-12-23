-- ================================================
-- SESSIONS TABLE
-- Secure file transfer sessions between users
-- ================================================
-- Version: 2.0
-- Description: Session management for encrypted file transfers
-- ================================================

CREATE TABLE sessions (
    -- Primary Key
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Participants
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id UUID REFERENCES users(id) ON DELETE SET NULL,
    receiver_email VARCHAR(255) NOT NULL,
    sender_email VARCHAR(255),  -- Cache for sender email (for display)
    
    -- Session Details
    message TEXT,
    status session_status DEFAULT 'PENDING' NOT NULL,
    approach VARCHAR(20) DEFAULT 'oob',  -- 'oob' or 'server'
    metadata JSONB,  -- Additional session metadata
    
    -- File Summary (for quick access)
    file_name VARCHAR(500),  -- Primary file name (if single file)
    file_size BIGINT,  -- Total file size
    
    -- Security
    encrypted_key TEXT,  -- Encrypted session key
    key_share TEXT,      -- Key share for receiver authentication
    
    -- Session Control
    max_downloads INTEGER DEFAULT -1 NOT NULL,  -- -1 = unlimited
    download_count INTEGER DEFAULT 0 NOT NULL,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    activated_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    
    -- Admin Actions
    suspension_reason TEXT,
    suspended_at TIMESTAMP WITH TIME ZONE,
    suspended_by UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Constraints
    CONSTRAINT sessions_receiver_email_lowercase CHECK (receiver_email = LOWER(receiver_email)),
    CONSTRAINT sessions_expires_after_created CHECK (expires_at > created_at),
    CONSTRAINT sessions_max_downloads_valid CHECK (max_downloads >= -1),
    CONSTRAINT sessions_download_count_valid CHECK (download_count >= 0),
    CONSTRAINT sessions_download_limit CHECK (max_downloads = -1 OR download_count <= max_downloads),
    CONSTRAINT sessions_different_users CHECK (sender_id != receiver_id OR receiver_id IS NULL)
);

-- Indexes for performance
CREATE INDEX idx_sessions_sender_id ON sessions(sender_id);
CREATE INDEX idx_sessions_receiver_id ON sessions(receiver_id);
CREATE INDEX idx_sessions_receiver_email ON sessions(receiver_email);
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_sessions_created_at ON sessions(created_at DESC);
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at);
CREATE INDEX idx_sessions_active ON sessions(status, expires_at) WHERE status IN ('PENDING', 'ACTIVE');

-- Comments
COMMENT ON TABLE sessions IS 'File transfer sessions between sender and receiver';
COMMENT ON COLUMN sessions.sender_id IS 'User who created the session and will upload files';
COMMENT ON COLUMN sessions.receiver_id IS 'User who will receive files (NULL until joined)';
COMMENT ON COLUMN sessions.receiver_email IS 'Email of intended receiver';
COMMENT ON COLUMN sessions.status IS 'Session lifecycle: PENDING → ACTIVE → COMPLETED/EXPIRED/FAILED';
COMMENT ON COLUMN sessions.encrypted_key IS 'Encrypted session key for file encryption';
COMMENT ON COLUMN sessions.key_share IS 'Key share for receiver authentication (split-key scheme)';
COMMENT ON COLUMN sessions.max_downloads IS 'Maximum download attempts (-1 for unlimited)';
