-- ================================================
-- Database Functions
-- Reusable Business Logic and Utilities
-- ================================================
-- Version: 1.0
-- Description: Stored procedures for common operations
-- ================================================

-- ================================================
-- Function: update_updated_at_column
-- Description: Automatically update updated_at timestamp
-- ================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION update_updated_at_column() IS 'Trigger function to auto-update updated_at timestamp on row changes';

-- ================================================
-- Function: expire_old_sessions
-- Description: Mark expired sessions as EXPIRED
-- Returns: Number of sessions expired
-- ================================================
CREATE OR REPLACE FUNCTION expire_old_sessions()
RETURNS INTEGER AS $$
DECLARE
    expired_count INTEGER;
BEGIN
    UPDATE sessions
    SET 
        status = 'EXPIRED',
        suspended_at = CURRENT_TIMESTAMP
    WHERE status IN ('PENDING', 'ACTIVE')
    AND expires_at < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS expired_count = ROW_COUNT;
    RETURN expired_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION expire_old_sessions() IS 'Batch update expired sessions. Returns count of expired sessions. Run periodically via cron/scheduler.';

-- ================================================
-- Function: validate_session_files
-- Description: Validate metadata.files array constraints
-- Enforces: Max 5 files, 50MB total size limit
-- ================================================
CREATE OR REPLACE FUNCTION validate_session_files()
RETURNS TRIGGER AS $$
DECLARE
    files_array JSONB;
    file_count INTEGER;
    total_size BIGINT := 0;
    file_item JSONB;
    file_size BIGINT;
BEGIN
    -- Check if metadata contains files array
    IF NEW.metadata ? 'files' THEN
        files_array := NEW.metadata->'files';
        
        -- Ensure it's an array
        IF jsonb_typeof(files_array) != 'array' THEN
            RAISE EXCEPTION 'metadata.files must be an array, got: %', jsonb_typeof(files_array);
        END IF;
        
        -- Get file count
        file_count := jsonb_array_length(files_array);
        
        -- Enforce maximum 5 files
        IF file_count > 5 THEN
            RAISE EXCEPTION 'Maximum 5 files allowed per session. Received: % files', file_count;
        END IF;
        
        -- Calculate total size and validate each file
        FOR file_item IN SELECT * FROM jsonb_array_elements(files_array)
        LOOP
            -- Validate file has required fields
            IF NOT (file_item ? 'name' AND file_item ? 'size') THEN
                RAISE EXCEPTION 'Each file must have "name" and "size" fields. Got: %', file_item;
            END IF;
            
            -- Extract and validate file size
            file_size := COALESCE((file_item->>'size')::BIGINT, 0);
            
            IF file_size <= 0 THEN
                RAISE EXCEPTION 'File size must be positive. Got: % for file: %', file_size, file_item->>'name';
            END IF;
            
            total_size := total_size + file_size;
        END LOOP;
        
        -- Enforce 50MB total size limit (52,428,800 bytes)
        IF total_size > 52428800 THEN
            RAISE EXCEPTION 'Total file size exceeds 50MB limit. Current size: % bytes (%.2f MB)', 
                total_size, 
                total_size::NUMERIC / 1048576;
        END IF;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION validate_session_files() IS 'Trigger function to enforce file upload limits: max 5 files, 50MB total size';

-- ================================================
-- Function: log_session_status_change
-- Description: Auto-log session status changes to audit_logs
-- ================================================
CREATE OR REPLACE FUNCTION log_session_status_change()
RETURNS TRIGGER AS $$
BEGIN
    -- Only log if status actually changed
    IF (TG_OP = 'UPDATE' AND OLD.status IS DISTINCT FROM NEW.status) THEN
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
                WHEN 'FAILED' THEN 'SESSION_FAILED'
                WHEN 'ACTIVE' THEN 'SESSION_ACCESSED'
                ELSE 'SESSION_CREATED'
            END,
            'session',
            NEW.session_id::TEXT,
            'SUCCESS',
            jsonb_build_object(
                'old_status', OLD.status,
                'new_status', NEW.status,
                'reason', NEW.suspension_reason
            )
        );
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION log_session_status_change() IS 'Trigger function to automatically audit session status changes';

-- ================================================
-- Function: clean_expired_refresh_tokens
-- Description: Delete expired refresh tokens
-- Returns: Number of tokens deleted
-- ================================================
CREATE OR REPLACE FUNCTION clean_expired_refresh_tokens()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM refresh_tokens
    WHERE expires_at < CURRENT_TIMESTAMP
    OR revoked = TRUE;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION clean_expired_refresh_tokens() IS 'Cleanup function for expired/revoked tokens. Run periodically via cron/scheduler.';
