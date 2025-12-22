-- ================================================
-- FILES TABLE
-- Metadata for uploaded encrypted files
-- ================================================
-- Version: 2.0
-- Description: File storage metadata with encryption information
-- ================================================

CREATE TABLE files (
    -- Primary Key
    file_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Session Association
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- File Information
    filename VARCHAR(500) NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_size BIGINT NOT NULL,
    encrypted_size BIGINT NOT NULL,
    content_type VARCHAR(255),
    
    -- Storage
    file_path TEXT NOT NULL,
    storage_location VARCHAR(50) DEFAULT 'local' NOT NULL,
    
    -- Encryption Details
    nonce BYTEA NOT NULL,
    tag BYTEA NOT NULL,
    checksum_sha256 CHAR(64) NOT NULL,
    
    -- Upload Details
    uploaded_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Download Tracking
    max_downloads INTEGER DEFAULT -1 NOT NULL,
    download_count INTEGER DEFAULT 0 NOT NULL,
    last_downloaded_at TIMESTAMP WITH TIME ZONE,
    
    -- Key Management
    key_expiry_hours INTEGER DEFAULT 24 NOT NULL,
    key_expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Constraints
    CONSTRAINT files_file_size_positive CHECK (file_size > 0),
    CONSTRAINT files_encrypted_size_positive CHECK (encrypted_size > 0),
    CONSTRAINT files_nonce_valid CHECK (LENGTH(nonce) = 12),
    CONSTRAINT files_tag_valid CHECK (LENGTH(tag) = 16),
    CONSTRAINT files_checksum_valid CHECK (checksum_sha256 ~ '^[a-f0-9]{64}$'),
    CONSTRAINT files_max_downloads_valid CHECK (max_downloads >= -1),
    CONSTRAINT files_download_count_valid CHECK (download_count >= 0),
    CONSTRAINT files_download_limit CHECK (max_downloads = -1 OR download_count <= max_downloads),
    CONSTRAINT files_key_expiry_positive CHECK (key_expiry_hours > 0)
);

-- Split Key Fragments Table
CREATE TABLE key_fragments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_id UUID NOT NULL REFERENCES files(file_id) ON DELETE CASCADE,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- Key Fragments (split-key scheme)
    server_half BYTEA NOT NULL,
    client_half_hash TEXT NOT NULL,
    
    -- OOB (Out-of-Band) Delivery
    oob_sent BOOLEAN DEFAULT FALSE NOT NULL,
    oob_sent_at TIMESTAMP WITH TIME ZONE,
    oob_accessed BOOLEAN DEFAULT FALSE NOT NULL,
    oob_accessed_at TIMESTAMP WITH TIME ZONE,
    
    -- Revocation
    revoked BOOLEAN DEFAULT FALSE NOT NULL,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Constraints
    CONSTRAINT key_fragments_expires_after_created CHECK (expires_at > created_at),
    CONSTRAINT key_fragments_unique_file UNIQUE (file_id)
);

-- Indexes for performance
CREATE INDEX idx_files_session_id ON files(session_id);
CREATE INDEX idx_files_uploaded_by ON files(uploaded_by);
CREATE INDEX idx_files_uploaded_at ON files(uploaded_at DESC);
CREATE INDEX idx_files_filename ON files(filename);
CREATE INDEX idx_files_key_expires_at ON files(key_expires_at);
CREATE INDEX idx_files_active ON files(session_id, key_expires_at) WHERE download_count < max_downloads OR max_downloads = -1;

CREATE INDEX idx_key_fragments_file_id ON key_fragments(file_id);
CREATE INDEX idx_key_fragments_session_id ON key_fragments(session_id);
CREATE INDEX idx_key_fragments_expires_at ON key_fragments(expires_at);
CREATE INDEX idx_key_fragments_revoked ON key_fragments(revoked) WHERE revoked = FALSE;
CREATE INDEX idx_key_fragments_oob_sent ON key_fragments(oob_sent) WHERE oob_sent = FALSE;

-- Comments
COMMENT ON TABLE files IS 'Encrypted file metadata and storage information';
COMMENT ON COLUMN files.filename IS 'Sanitized filename for storage';
COMMENT ON COLUMN files.original_filename IS 'Original filename from user upload';
COMMENT ON COLUMN files.file_size IS 'Original file size in bytes before encryption';
COMMENT ON COLUMN files.encrypted_size IS 'Encrypted file size in bytes';
COMMENT ON COLUMN files.nonce IS 'AES-GCM nonce (12 bytes)';
COMMENT ON COLUMN files.tag IS 'AES-GCM authentication tag (16 bytes)';
COMMENT ON COLUMN files.checksum_sha256 IS 'SHA-256 checksum of encrypted file for integrity';

COMMENT ON TABLE key_fragments IS 'Split-key fragments for secure file access (server half + client half)';
COMMENT ON COLUMN key_fragments.server_half IS 'Server-stored key fragment';
COMMENT ON COLUMN key_fragments.client_half_hash IS 'Hash of client key fragment for validation';
COMMENT ON COLUMN key_fragments.oob_sent IS 'Whether client half was sent via out-of-band channel (email)';
