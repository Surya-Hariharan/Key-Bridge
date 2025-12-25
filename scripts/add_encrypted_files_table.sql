-- ================================================
-- ADD ENCRYPTED_FILES TABLE
-- ================================================
-- This table is used by the file encryption service
-- to store encrypted file metadata
-- ================================================

CREATE TABLE IF NOT EXISTS encrypted_files (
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
    last_downloaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Status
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

COMMENT ON TABLE encrypted_files IS 'Encrypted file metadata and storage information';
COMMENT ON COLUMN encrypted_files.file_path IS 'Relative path to encrypted file on disk';
COMMENT ON COLUMN encrypted_files.original_filename IS 'Original filename from user upload';
COMMENT ON COLUMN encrypted_files.nonce IS 'AES-GCM nonce (12 bytes)';
COMMENT ON COLUMN encrypted_files.tag IS 'AES-GCM authentication tag (16 bytes)';
COMMENT ON COLUMN encrypted_files.checksum_sha256 IS 'SHA-256 checksum for integrity verification';

-- Create index for fast lookups
CREATE INDEX IF NOT EXISTS idx_encrypted_files_session_id ON encrypted_files(session_id);
CREATE INDEX IF NOT EXISTS idx_encrypted_files_uploaded_by ON encrypted_files(uploaded_by);

-- Update key_fragments to reference encrypted_files if the column exists in files table
-- First check if we need to add file_id to key_fragments
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'key_fragments' AND column_name = 'file_id'
    ) THEN
        -- Add file_id column to key_fragments (optional, for future use)
        ALTER TABLE key_fragments ADD COLUMN IF NOT EXISTS file_id UUID REFERENCES encrypted_files(id) ON DELETE CASCADE;
    END IF;
    
    RAISE NOTICE 'encrypted_files table created successfully';
END $$;
