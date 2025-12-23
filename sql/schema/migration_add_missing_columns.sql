-- ================================================
-- MIGRATION: Add missing columns to sessions table
-- ================================================
-- Date: 2025-12-23
-- Description: Add sender_email, file_name, file_size, approach, and metadata columns
-- ================================================

-- Add missing columns to sessions table
ALTER TABLE sessions 
ADD COLUMN IF NOT EXISTS sender_email VARCHAR(255),
ADD COLUMN IF NOT EXISTS file_name VARCHAR(500),
ADD COLUMN IF NOT EXISTS file_size BIGINT,
ADD COLUMN IF NOT EXISTS approach VARCHAR(20) DEFAULT 'oob',
ADD COLUMN IF NOT EXISTS metadata JSONB;

-- Add comments for new columns
COMMENT ON COLUMN sessions.sender_email IS 'Cached sender email for display purposes';
COMMENT ON COLUMN sessions.file_name IS 'Primary file name for quick reference (single file sessions)';
COMMENT ON COLUMN sessions.file_size IS 'Total size of all files in session';
COMMENT ON COLUMN sessions.approach IS 'Key exchange approach: oob (out-of-band) or server (server-mediated)';
COMMENT ON COLUMN sessions.metadata IS 'Additional session metadata stored as JSON';

-- Update existing rows to populate sender_email from users table
UPDATE sessions s
SET sender_email = u.email
FROM users u
WHERE s.sender_id = u.id AND s.sender_email IS NULL;

COMMENT ON TABLE sessions IS 'Updated: Added sender_email, file_name, file_size, approach, and metadata columns';
