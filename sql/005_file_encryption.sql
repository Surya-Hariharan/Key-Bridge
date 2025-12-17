-- File encryption and split-key handling schema
-- Secure file storage with server-side encryption and OOB key fragments

-- Encrypted files storage metadata
CREATE TABLE IF NOT EXISTS encrypted_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,  -- Relative path in data/encrypted_messages/
    original_filename TEXT NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    encrypted_size_bytes BIGINT NOT NULL,
    nonce BYTEA NOT NULL,  -- 12-byte AES-GCM nonce
    tag BYTEA NOT NULL,  -- 16-byte authentication tag
    encryption_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    uploaded_by UUID NOT NULL REFERENCES users(id),
    
    -- File metadata
    content_type TEXT,
    checksum_sha256 TEXT,  -- SHA-256 of original file
    
    -- Access control
    download_count INTEGER DEFAULT 0,
    max_downloads INTEGER DEFAULT -1,  -- -1 = unlimited
    last_downloaded_at TIMESTAMP WITH TIME ZONE,
    last_downloaded_by UUID REFERENCES users(id),
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE,
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    UNIQUE(session_id),
    CONSTRAINT positive_file_size CHECK (file_size_bytes > 0),
    CONSTRAINT positive_encrypted_size CHECK (encrypted_size_bytes > 0)
);

-- Key fragments for split-key security
CREATE TABLE IF NOT EXISTS key_fragments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- Server half (encrypted at rest)
    server_half_encrypted BYTEA NOT NULL,  -- Encrypted using server master key
    server_half_iv BYTEA NOT NULL,  -- IV for server half encryption
    
    -- Client half tracking
    client_half_sent BOOLEAN DEFAULT FALSE,
    client_half_sent_at TIMESTAMP WITH TIME ZONE,
    client_half_recipient_email TEXT NOT NULL,
    
    -- Expiry and single-use enforcement
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    is_expired BOOLEAN DEFAULT FALSE,
    
    -- Usage tracking
    access_attempts INTEGER DEFAULT 0,
    successful_access_at TIMESTAMP WITH TIME ZONE,
    accessed_by UUID REFERENCES users(id),
    
    -- Revocation
    is_revoked BOOLEAN DEFAULT FALSE,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,
    
    UNIQUE(session_id),
    CONSTRAINT expiry_in_future CHECK (expires_at > created_at)
);

-- OOB key delivery tracking
CREATE TABLE IF NOT EXISTS oob_deliveries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    recipient_email TEXT NOT NULL,
    
    -- Delivery status
    status TEXT NOT NULL DEFAULT 'PENDING',  -- PENDING, SENT, FAILED, EXPIRED
    delivery_attempts INTEGER DEFAULT 0,
    last_attempt_at TIMESTAMP WITH TIME ZONE,
    sent_at TIMESTAMP WITH TIME ZONE,
    
    -- Email metadata
    email_provider TEXT,  -- 'smtp', 'sendgrid', etc.
    message_id TEXT,  -- Provider message ID
    
    -- Key fragment info (NOT the actual key)
    key_fragment_length INTEGER,
    key_fragment_hash TEXT,  -- SHA-256 hash for verification
    
    -- Security
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    accessed BOOLEAN DEFAULT FALSE,
    accessed_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT valid_status CHECK (status IN ('PENDING', 'SENT', 'FAILED', 'EXPIRED'))
);

-- Indexes for performance
CREATE INDEX idx_encrypted_files_session ON encrypted_files(session_id);
CREATE INDEX idx_encrypted_files_uploaded_by ON encrypted_files(uploaded_by);
CREATE INDEX idx_encrypted_files_deleted ON encrypted_files(is_deleted) WHERE is_deleted = FALSE;

CREATE INDEX idx_key_fragments_session ON key_fragments(session_id);
CREATE INDEX idx_key_fragments_expired ON key_fragments(is_expired) WHERE is_expired = FALSE;
CREATE INDEX idx_key_fragments_revoked ON key_fragments(is_revoked) WHERE is_revoked = FALSE;
CREATE INDEX idx_key_fragments_expiry ON key_fragments(expires_at);

CREATE INDEX idx_oob_deliveries_session ON oob_deliveries(session_id);
CREATE INDEX idx_oob_deliveries_status ON oob_deliveries(status);
CREATE INDEX idx_oob_deliveries_accessed ON oob_deliveries(accessed);

-- Function to automatically expire key fragments
CREATE OR REPLACE FUNCTION expire_key_fragments()
RETURNS INTEGER AS $$
DECLARE
    expired_count INTEGER;
BEGIN
    UPDATE key_fragments
    SET is_expired = TRUE
    WHERE expires_at < NOW()
    AND is_expired = FALSE;
    
    GET DIAGNOSTICS expired_count = ROW_COUNT;
    RETURN expired_count;
END;
$$ LANGUAGE plpgsql;

-- Function to validate key fragment is usable
CREATE OR REPLACE FUNCTION key_fragment_is_usable(p_session_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
    v_usable BOOLEAN;
BEGIN
    SELECT 
        NOT is_expired 
        AND NOT is_revoked 
        AND expires_at > NOW()
        AND client_half_sent = TRUE
    INTO v_usable
    FROM key_fragments
    WHERE session_id = p_session_id;
    
    RETURN COALESCE(v_usable, FALSE);
END;
$$ LANGUAGE plpgsql;

-- Function to check download limits
CREATE OR REPLACE FUNCTION check_download_limit(p_session_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
    v_max_downloads INTEGER;
    v_current_downloads INTEGER;
BEGIN
    SELECT max_downloads, download_count
    INTO v_max_downloads, v_current_downloads
    FROM encrypted_files
    WHERE session_id = p_session_id
    AND is_deleted = FALSE;
    
    -- -1 means unlimited
    IF v_max_downloads = -1 THEN
        RETURN TRUE;
    END IF;
    
    -- Check if limit reached
    RETURN COALESCE(v_current_downloads < v_max_downloads, FALSE);
END;
$$ LANGUAGE plpgsql;

-- Trigger to update OOB delivery status on expiry
CREATE OR REPLACE FUNCTION update_oob_delivery_expiry()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.expires_at <= NOW() AND NEW.status != 'EXPIRED' THEN
        NEW.status = 'EXPIRED';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_oob_delivery_expiry
    BEFORE UPDATE ON oob_deliveries
    FOR EACH ROW
    EXECUTE FUNCTION update_oob_delivery_expiry();

-- Comments for documentation
COMMENT ON TABLE encrypted_files IS 'Metadata for encrypted files stored on server. Files encrypted with session-derived AES keys.';
COMMENT ON TABLE key_fragments IS 'Split AES key fragments. Server half encrypted at rest, client half sent via OOB email.';
COMMENT ON TABLE oob_deliveries IS 'Tracks out-of-band key fragment delivery via email.';

COMMENT ON COLUMN encrypted_files.file_path IS 'Relative path in data/encrypted_messages/ directory';
COMMENT ON COLUMN encrypted_files.nonce IS '12-byte AES-GCM nonce used for encryption';
COMMENT ON COLUMN encrypted_files.tag IS '16-byte authentication tag for AES-GCM';
COMMENT ON COLUMN encrypted_files.max_downloads IS 'Maximum download attempts allowed. -1 = unlimited.';

COMMENT ON COLUMN key_fragments.server_half_encrypted IS 'Server key half encrypted with master key (never plain)';
COMMENT ON COLUMN key_fragments.client_half_sent IS 'TRUE after OOB email sent successfully';
COMMENT ON COLUMN key_fragments.expires_at IS 'Key fragment expiry time. Decryption fails after expiry.';

COMMENT ON FUNCTION expire_key_fragments IS 'Automatically marks expired key fragments as unusable';
COMMENT ON FUNCTION key_fragment_is_usable IS 'Checks if key fragment is valid, not expired, not revoked, and client half sent';
COMMENT ON FUNCTION check_download_limit IS 'Validates download count against max_downloads limit';
