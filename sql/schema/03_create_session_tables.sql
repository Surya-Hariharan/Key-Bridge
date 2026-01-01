-- ================================================
-- SESSION TABLES: FILE TRANSFERS & ENCRYPTION
-- ================================================
-- Description: Sessions, files, encrypted_files, key fragments, and DH key exchange
-- Version: 4.0
-- Author: KeyBridge Team
-- Date: 2025-12-23
-- ================================================

-- ================================================
-- SESSIONS TABLE
-- ================================================
DROP TABLE IF EXISTS sessions CASCADE;

CREATE TABLE sessions (
    -- Primary Key
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Participants
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id UUID REFERENCES users(id) ON DELETE SET NULL,
    receiver_email VARCHAR(255) NOT NULL,
    sender_email VARCHAR(255),
    
    -- Session Details
    message TEXT,
    status session_status DEFAULT 'PENDING' NOT NULL,
    approach VARCHAR(20) DEFAULT 'oob',  -- 'oob' or 'server'
    metadata JSONB DEFAULT '{}'::JSONB,
    
    -- File Summary (cached for performance)
    file_name VARCHAR(500),
    file_size BIGINT,
    
    -- Security
    encrypted_key TEXT,
    key_share TEXT,
    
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

COMMENT ON TABLE sessions IS 'File transfer sessions between sender and receiver';
COMMENT ON COLUMN sessions.sender_id IS 'User who created the session and uploads files';
COMMENT ON COLUMN sessions.receiver_id IS 'User who receives files (NULL until session joined)';
COMMENT ON COLUMN sessions.receiver_email IS 'Intended recipient email address';
COMMENT ON COLUMN sessions.sender_email IS 'Cached sender email for display (denormalized)';
COMMENT ON COLUMN sessions.status IS 'Lifecycle: PENDING → ACTIVE → COMPLETED/EXPIRED/FAILED';
COMMENT ON COLUMN sessions.approach IS 'Key exchange: oob (out-of-band) or server (server-mediated)';
COMMENT ON COLUMN sessions.encrypted_key IS 'Encrypted session key for file encryption';
COMMENT ON COLUMN sessions.key_share IS 'Key share for receiver authentication (split-key)';
COMMENT ON COLUMN sessions.max_downloads IS 'Maximum downloads allowed (-1 = unlimited)';

-- ================================================
-- FILES TABLE
-- ================================================
DROP TABLE IF EXISTS files CASCADE;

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
    
    -- Encryption Details (AES-GCM)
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

COMMENT ON TABLE files IS 'Encrypted file metadata and storage information';
COMMENT ON COLUMN files.filename IS 'Sanitized filename for storage';
COMMENT ON COLUMN files.original_filename IS 'Original filename from user upload';
COMMENT ON COLUMN files.nonce IS 'AES-GCM nonce (12 bytes)';
COMMENT ON COLUMN files.tag IS 'AES-GCM authentication tag (16 bytes)';
COMMENT ON COLUMN files.checksum_sha256 IS 'SHA-256 checksum for integrity verification';

-- ================================================
-- ENCRYPTED FILES TABLE
-- ================================================
DROP TABLE IF EXISTS encrypted_files CASCADE;

CREATE TABLE encrypted_files (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Session Association
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- File Information
    file_path TEXT NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    encrypted_size_bytes BIGINT NOT NULL,
    content_type VARCHAR(255),
    
    -- Encryption Details (AES-GCM)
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
    last_downloaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Soft Delete
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT encrypted_files_file_size_positive CHECK (file_size_bytes > 0),
    CONSTRAINT encrypted_files_encrypted_size_positive CHECK (encrypted_size_bytes > 0),
    CONSTRAINT encrypted_files_nonce_valid CHECK (LENGTH(nonce) = 12),
    CONSTRAINT encrypted_files_tag_valid CHECK (LENGTH(tag) = 16),
    CONSTRAINT encrypted_files_checksum_valid CHECK (checksum_sha256 ~ '^[a-f0-9]{64}$'),
    CONSTRAINT encrypted_files_max_downloads_valid CHECK (max_downloads >= -1),
    CONSTRAINT encrypted_files_download_count_valid CHECK (download_count >= 0),
    CONSTRAINT encrypted_files_download_limit CHECK (max_downloads = -1 OR download_count <= max_downloads)
);

COMMENT ON TABLE encrypted_files IS 'Encrypted file metadata with download tracking and soft delete support';
COMMENT ON COLUMN encrypted_files.nonce IS 'AES-GCM nonce (12 bytes)';
COMMENT ON COLUMN encrypted_files.tag IS 'AES-GCM authentication tag (16 bytes)';
COMMENT ON COLUMN encrypted_files.checksum_sha256 IS 'SHA-256 checksum for integrity verification';
COMMENT ON COLUMN encrypted_files.is_deleted IS 'Soft delete flag for file recovery';

-- ================================================
-- KEY FRAGMENTS TABLE
-- ================================================
DROP TABLE IF EXISTS key_fragments CASCADE;

CREATE TABLE key_fragments (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Associations
    file_id UUID UNIQUE NOT NULL REFERENCES files(file_id) ON DELETE CASCADE,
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
    CONSTRAINT key_fragments_expires_after_created CHECK (expires_at > created_at)
);

COMMENT ON TABLE key_fragments IS 'Split-key fragments for enhanced security';
COMMENT ON COLUMN key_fragments.server_half IS 'Server-stored key fragment';
COMMENT ON COLUMN key_fragments.client_half_hash IS 'Hash of client-stored key fragment';
COMMENT ON COLUMN key_fragments.oob_sent IS 'Whether OOB message sent to receiver';
COMMENT ON COLUMN key_fragments.oob_accessed IS 'Whether receiver accessed OOB link';

-- ================================================
-- DH KEYS TABLE (Diffie-Hellman Key Exchange)
-- ================================================
DROP TABLE IF EXISTS dh_keys CASCADE;

CREATE TABLE dh_keys (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Session Association
    session_id UUID UNIQUE NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- DH Public Keys (private keys NEVER stored)
    public_a BYTEA NOT NULL,  -- Sender's public key (32 bytes for X25519)
    public_b BYTEA,            -- Receiver's public key (NULL until joined)
    
    -- Exchange Method
    exchange_method exchange_method DEFAULT 'INSECURE' NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT dh_keys_public_a_valid CHECK (LENGTH(public_a) = 32),
    CONSTRAINT dh_keys_public_b_valid CHECK (public_b IS NULL OR LENGTH(public_b) = 32)
);

COMMENT ON TABLE dh_keys IS 'Diffie-Hellman public keys for session key exchange';
COMMENT ON COLUMN dh_keys.public_a IS 'Sender public key (X25519, 32 bytes)';
COMMENT ON COLUMN dh_keys.public_b IS 'Receiver public key (X25519, 32 bytes, NULL until joined)';
COMMENT ON COLUMN dh_keys.exchange_method IS 'SECURE_EMAIL (MITM-resistant) or INSECURE (demo)';

-- ================================================
-- VRH RECORDS TABLE (Variable Round Hash)
-- ================================================
DROP TABLE IF EXISTS vrh_records CASCADE;

CREATE TABLE vrh_records (
    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Session Association
    session_id UUID UNIQUE NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- VRH Data
    hash_value TEXT NOT NULL,
    rounds INTEGER NOT NULL,
    input_metadata JSONB DEFAULT '{}'::JSONB,
    
    -- Validation Status
    validated_at TIMESTAMP WITH TIME ZONE,
    validation_attempts INTEGER DEFAULT 0 NOT NULL,
    last_validation_at TIMESTAMP WITH TIME ZONE,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT vrh_rounds_valid CHECK (rounds >= 100 AND rounds <= 10000),
    CONSTRAINT vrh_validation_attempts_positive CHECK (validation_attempts >= 0)
);

COMMENT ON TABLE vrh_records IS 'Variable Round Hash records for tamper detection';
COMMENT ON COLUMN vrh_records.rounds IS 'Number of hash iterations (100-10000)';
COMMENT ON COLUMN vrh_records.hash_value IS 'Final hash value after N rounds';

-- ================================================
-- SUCCESS MESSAGE
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'Session tables created: sessions, files, encrypted_files, key_fragments, dh_keys, vrh_records';
END $$;

