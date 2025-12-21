-- ================================================
-- Enhanced Session Features
-- Add sender_email, message, and file metadata support
-- ================================================

-- Add sender email field to sessions
ALTER TABLE sessions 
ADD COLUMN IF NOT EXISTS sender_email VARCHAR(255);

-- Add message field for sender's note to receiver
ALTER TABLE sessions
ADD COLUMN IF NOT EXISTS message TEXT;

-- Update metadata to track files array (supports multiple files)
-- metadata will store: {"files": [{"name": "file1.txt", "size": 123, "encrypted_key": "..."}, ...]}

-- Add constraint to ensure sender_email is lowercase
ALTER TABLE sessions
ADD CONSTRAINT IF NOT EXISTS sessions_sender_email_lower_check 
CHECK (sender_email IS NULL OR sender_email = LOWER(sender_email));

-- Add index on sender_email for queries
CREATE INDEX IF NOT EXISTS idx_sessions_sender_email ON sessions(sender_email);

-- Comments
COMMENT ON COLUMN sessions.sender_email IS 'Email address of the session sender (for display purposes)';
COMMENT ON COLUMN sessions.message IS 'Optional message from sender to receiver';
COMMENT ON COLUMN sessions.metadata IS 'JSON metadata including files array: {files: [{name, size, encrypted_key}, ...]}';

-- Function to validate file metadata in sessions
CREATE OR REPLACE FUNCTION validate_session_files()
RETURNS TRIGGER AS $$
DECLARE
    files_array JSONB;
    file_count INTEGER;
    total_size BIGINT := 0;
    file_item JSONB;
BEGIN
    -- Check if metadata contains files array
    IF NEW.metadata ? 'files' THEN
        files_array := NEW.metadata->'files';
        
        -- Ensure it's an array
        IF jsonb_typeof(files_array) != 'array' THEN
            RAISE EXCEPTION 'metadata.files must be an array';
        END IF;
        
        -- Get file count
        file_count := jsonb_array_length(files_array);
        
        -- Enforce maximum 5 files
        IF file_count > 5 THEN
            RAISE EXCEPTION 'Maximum 5 files allowed per session, got %', file_count;
        END IF;
        
        -- Calculate total size and enforce 50MB limit
        FOR file_item IN SELECT * FROM jsonb_array_elements(files_array)
        LOOP
            total_size := total_size + COALESCE((file_item->>'size')::BIGINT, 0);
        END LOOP;
        
        -- 50MB = 52428800 bytes
        IF total_size > 52428800 THEN
            RAISE EXCEPTION 'Total file size exceeds 50MB limit. Current: % bytes', total_size;
        END IF;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to validate files on insert/update
DROP TRIGGER IF EXISTS trigger_validate_session_files ON sessions;
CREATE TRIGGER trigger_validate_session_files
    BEFORE INSERT OR UPDATE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION validate_session_files();

-- Update session_status enum to include FAILED status
DO $$ 
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_type t
        JOIN pg_enum e ON t.oid = e.enumtypid
        WHERE t.typname = 'session_status' AND e.enumlabel = 'FAILED'
    ) THEN
        ALTER TYPE session_status ADD VALUE 'FAILED';
    END IF;
END $$;

COMMENT ON TYPE session_status IS 'Session lifecycle states: PENDING (created), ACTIVE (both parties joined), SUSPENDED (paused), EXPIRED (time limit reached), COMPLETED (successful transfer), FAILED (error occurred)';
