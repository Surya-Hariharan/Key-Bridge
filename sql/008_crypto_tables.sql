-- ================================================
-- Cryptographic Tables
-- Advanced Crypto Features: DH Keys, VRH, File Encryption, Split Keys
-- ================================================
-- Version: 1.0
-- Description: Tables for X25519 DH exchange, VRH validation, and split-key encryption
-- ================================================

-- ================================================
-- DH Keys Table
-- Stores public keys for Diffie-Hellman key exchange
-- ================================================
CREATE TABLE dh_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID UNIQUE NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- DH Public Keys (private keys NEVER stored)
    public_a BYTEA NOT NULL,  -- Sender's public key
    public_b BYTEA,            -- Receiver's public key (NULL until receiver joins)
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT dh_keys_public_a_valid CHECK (LENGTH(public_a) = 32),
    CONSTRAINT dh_keys_public_b_valid CHECK (public_b IS NULL OR LENGTH(public_b) = 32)
);

-- ================================================
-- VRH Records Table
-- Variable Round Hash for tamper detection
-- ================================================
CREATE TABLE vrh_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID UNIQUE NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- VRH Data
    hash_value TEXT NOT NULL,
    rounds INTEGER NOT NULL,
    input_metadata JSONB DEFAULT '{}'::JSONB NOT NULL,
    
    -- Validation Status
    validated_at TIMESTAMP WITH TIME ZONE,
    validation_attempts INTEGER DEFAULT 0 NOT NULL,
    last_validation_at TIMESTAMP WITH TIME ZONE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT vrh_rounds_valid CHECK (rounds >= 100 AND rounds <= 10000),
    CONSTRAINT vrh_validation_attempts_positive CHECK (validation_attempts >= 0)
);

-- ================================================
-- Encrypted Files Table
-- Metadata for encrypted file storage
-- ================================================
CREATE TABLE encrypted_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- File Information
    file_path TEXT NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    content_type VARCHAR(255),
    
    -- File Sizes
    file_size_bytes BIGINT NOT NULL,
    encrypted_size_bytes BIGINT NOT NULL,
    
    -- Encryption Data
    nonce BYTEA NOT NULL,
    tag BYTEA NOT NULL,
    
    -- Security
    checksum_sha256 TEXT NOT NULL,
    
    -- Upload Details
    uploaded_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Download Tracking
    max_downloads INTEGER DEFAULT -1 NOT NULL,  -- -1 = unlimited
    download_count INTEGER DEFAULT 0 NOT NULL,
    last_downloaded_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT encrypted_files_file_size_positive CHECK (file_size_bytes > 0),
    CONSTRAINT encrypted_files_encrypted_size_positive CHECK (encrypted_size_bytes > 0),
    CONSTRAINT encrypted_files_nonce_valid CHECK (LENGTH(nonce) = 12),
    CONSTRAINT encrypted_files_tag_valid CHECK (LENGTH(tag) = 16),
    CONSTRAINT encrypted_files_checksum_valid CHECK (LENGTH(checksum_sha256) = 64),
    CONSTRAINT encrypted_files_max_downloads_valid CHECK (max_downloads >= -1),
    CONSTRAINT encrypted_files_download_count_valid CHECK (download_count >= 0),
    CONSTRAINT encrypted_files_download_limit CHECK (max_downloads = -1 OR download_count <= max_downloads)
);

-- ================================================
-- Key Fragments Table
-- Split-key storage for two-factor security
-- ================================================
CREATE TABLE key_fragments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- Server Half (encrypted)
    server_half_encrypted BYTEA NOT NULL,
    server_half_iv BYTEA NOT NULL,
    
    -- Client Half (sent via OOB email)
    client_half_recipient_email VARCHAR(255) NOT NULL,
    
    -- Fragment Status
    is_used BOOLEAN DEFAULT FALSE NOT NULL,
    is_expired BOOLEAN DEFAULT FALSE NOT NULL,
    is_revoked BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Expiry Management
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,
    
    -- Constraints
    CONSTRAINT key_fragments_email_lower CHECK (client_half_recipient_email = LOWER(client_half_recipient_email)),
    CONSTRAINT key_fragments_email_format CHECK (client_half_recipient_email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT key_fragments_server_half_valid CHECK (LENGTH(server_half_encrypted) > 0),
    CONSTRAINT key_fragments_iv_valid CHECK (LENGTH(server_half_iv) = 16),
    CONSTRAINT key_fragments_expires_after_created CHECK (expires_at > created_at)
);

-- ================================================
-- OOB Deliveries Table
-- Out-of-Band email delivery tracking
-- ================================================
CREATE TABLE oob_deliveries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- Recipient Information
    recipient_email VARCHAR(255) NOT NULL,
    
    -- Key Fragment Data
    key_fragment_length INTEGER NOT NULL,
    key_fragment_hash TEXT NOT NULL,
    
    -- Delivery Status
    sent_at TIMESTAMP WITH TIME ZONE,
    delivered_at TIMESTAMP WITH TIME ZONE,
    opened_at TIMESTAMP WITH TIME ZONE,
    failed_at TIMESTAMP WITH TIME ZONE,
    failure_reason TEXT,
    
    -- Retry Logic
    retry_count INTEGER DEFAULT 0 NOT NULL,
    max_retries INTEGER DEFAULT 3 NOT NULL,
    
    -- Expiry
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT oob_deliveries_email_lower CHECK (recipient_email = LOWER(recipient_email)),
    CONSTRAINT oob_deliveries_email_format CHECK (recipient_email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'),
    CONSTRAINT oob_deliveries_key_length_positive CHECK (key_fragment_length > 0),
    CONSTRAINT oob_deliveries_hash_valid CHECK (LENGTH(key_fragment_hash) = 64),
    CONSTRAINT oob_deliveries_retry_valid CHECK (retry_count >= 0 AND retry_count <= max_retries),
    CONSTRAINT oob_deliveries_expires_after_created CHECK (expires_at > created_at)
);

-- ================================================
-- Indexes for Performance
-- ================================================

-- DH Keys Indexes
CREATE INDEX idx_dh_keys_session_id ON dh_keys(session_id);
CREATE INDEX idx_dh_keys_created_at ON dh_keys(created_at);

-- VRH Records Indexes
CREATE INDEX idx_vrh_records_session_id ON vrh_records(session_id);
CREATE INDEX idx_vrh_records_validated ON vrh_records(validated_at) WHERE validated_at IS NOT NULL;
CREATE INDEX idx_vrh_records_created_at ON vrh_records(created_at);

-- Encrypted Files Indexes
CREATE INDEX idx_encrypted_files_session_id ON encrypted_files(session_id);
CREATE INDEX idx_encrypted_files_uploaded_by ON encrypted_files(uploaded_by);
CREATE INDEX idx_encrypted_files_uploaded_at ON encrypted_files(uploaded_at);
CREATE INDEX idx_encrypted_files_checksum ON encrypted_files(checksum_sha256);

-- Key Fragments Indexes
CREATE INDEX idx_key_fragments_session_id ON key_fragments(session_id);
CREATE INDEX idx_key_fragments_recipient_email ON key_fragments(client_half_recipient_email);
CREATE INDEX idx_key_fragments_expires_at ON key_fragments(expires_at);
CREATE INDEX idx_key_fragments_status ON key_fragments(is_used, is_expired, is_revoked);
CREATE INDEX idx_key_fragments_active ON key_fragments(session_id) 
    WHERE is_used = FALSE AND is_expired = FALSE AND is_revoked = FALSE;

-- OOB Deliveries Indexes
CREATE INDEX idx_oob_deliveries_session_id ON oob_deliveries(session_id);
CREATE INDEX idx_oob_deliveries_recipient_email ON oob_deliveries(recipient_email);
CREATE INDEX idx_oob_deliveries_sent_at ON oob_deliveries(sent_at);
CREATE INDEX idx_oob_deliveries_expires_at ON oob_deliveries(expires_at);
CREATE INDEX idx_oob_deliveries_pending ON oob_deliveries(session_id) 
    WHERE sent_at IS NULL AND failed_at IS NULL;

-- ================================================
-- Triggers
-- ================================================

-- Auto-update updated_at for dh_keys
CREATE TRIGGER trigger_dh_keys_updated_at
    BEFORE UPDATE ON dh_keys
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ================================================
-- Comments
-- ================================================
COMMENT ON TABLE dh_keys IS 'X25519 Diffie-Hellman public keys for secure key agreement. Private keys NEVER stored.';
COMMENT ON TABLE vrh_records IS 'Variable Round Hash records for tamper detection (100-10,000 SHA-256 rounds)';
COMMENT ON TABLE encrypted_files IS 'Metadata for AES-256-GCM encrypted files with download tracking';
COMMENT ON TABLE key_fragments IS 'Split-key storage: server half encrypted in DB, client half sent via OOB email';
COMMENT ON TABLE oob_deliveries IS 'Out-of-Band email delivery tracking for key fragments';

COMMENT ON COLUMN dh_keys.public_a IS 'Sender X25519 public key (32 bytes)';
COMMENT ON COLUMN dh_keys.public_b IS 'Receiver X25519 public key (32 bytes, NULL until receiver joins)';
COMMENT ON COLUMN vrh_records.hash_value IS 'Variable round SHA-256 hash for tamper detection';
COMMENT ON COLUMN vrh_records.rounds IS 'Number of hashing rounds (100-10,000)';
COMMENT ON COLUMN encrypted_files.nonce IS 'AES-GCM nonce (12 bytes)';
COMMENT ON COLUMN encrypted_files.tag IS 'AES-GCM authentication tag (16 bytes)';
COMMENT ON COLUMN key_fragments.server_half_encrypted IS 'Encrypted half of AES key stored on server';
COMMENT ON COLUMN key_fragments.server_half_iv IS 'IV for server half encryption (16 bytes)';
COMMENT ON COLUMN oob_deliveries.key_fragment_hash IS 'SHA-256 hash of client half for verification';
