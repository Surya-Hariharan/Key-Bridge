-- ================================================
-- SESSION DELETION ENHANCEMENTS
-- Materialized views, triggers, and procedures for session management
-- ================================================
-- Version: 1.0
-- Description: Performance and integrity structures for session deletion
-- ================================================

-- ================================================
-- DELETION ARCHIVE TABLE
-- Archive deleted sessions for audit trail
-- ================================================
CREATE TABLE IF NOT EXISTS deleted_sessions_archive (
    -- Archive Entry
    archive_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Original Session Data
    session_id UUID NOT NULL,
    sender_id UUID NOT NULL,
    receiver_id UUID,
    receiver_email VARCHAR(255) NOT NULL,
    sender_email VARCHAR(255),
    
    -- Session Details
    status session_status NOT NULL,
    approach VARCHAR(20),
    message TEXT,
    file_name VARCHAR(500),
    file_size BIGINT,
    
    -- Timing
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    deleted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Deletion Context
    deleted_by UUID NOT NULL,
    deletion_reason TEXT,
    deletion_ip_address INET,
    
    -- Metadata
    session_metadata JSONB,
    
    -- Constraints
    CONSTRAINT deleted_sessions_archive_deleted_after_created CHECK (deleted_at >= created_at)
);

-- Index for archive queries
CREATE INDEX idx_deleted_sessions_archive_session_id ON deleted_sessions_archive(session_id);
CREATE INDEX idx_deleted_sessions_archive_sender_id ON deleted_sessions_archive(sender_id);
CREATE INDEX idx_deleted_sessions_archive_deleted_at ON deleted_sessions_archive(deleted_at DESC);
CREATE INDEX idx_deleted_sessions_archive_deleted_by ON deleted_sessions_archive(deleted_by);

-- ================================================
-- MATERIALIZED VIEW: Session Summary by User
-- Quick session counts and statistics per user
-- ================================================
CREATE MATERIALIZED VIEW IF NOT EXISTS user_session_summary AS
SELECT 
    u.id as user_id,
    u.email,
    COUNT(DISTINCT s.session_id) FILTER (WHERE s.sender_id = u.id) as sessions_created,
    COUNT(DISTINCT s.session_id) FILTER (WHERE s.receiver_id = u.id) as sessions_received,
    COUNT(DISTINCT s.session_id) FILTER (WHERE s.sender_id = u.id AND s.status = 'ACTIVE') as active_sessions,
    COUNT(DISTINCT s.session_id) FILTER (WHERE s.sender_id = u.id AND s.status = 'PENDING') as pending_sessions,
    COUNT(DISTINCT s.session_id) FILTER (WHERE s.sender_id = u.id AND s.status = 'COMPLETED') as completed_sessions,
    MAX(s.created_at) FILTER (WHERE s.sender_id = u.id) as last_session_created_at,
    MAX(s.created_at) FILTER (WHERE s.receiver_id = u.id) as last_session_received_at,
    COALESCE(SUM(s.file_size) FILTER (WHERE s.sender_id = u.id), 0) as total_bytes_sent,
    COALESCE(SUM(s.file_size) FILTER (WHERE s.receiver_id = u.id), 0) as total_bytes_received
FROM 
    users u
    LEFT JOIN sessions s ON (u.id = s.sender_id OR u.id = s.receiver_id)
GROUP BY 
    u.id, u.email;

-- Index for quick lookups
CREATE UNIQUE INDEX idx_user_session_summary_user_id ON user_session_summary(user_id);

-- ================================================
-- TRIGGER: Archive Session Before Deletion
-- Automatically archive session data before deletion
-- ================================================
CREATE OR REPLACE FUNCTION archive_session_before_delete()
RETURNS TRIGGER AS $$
BEGIN
    -- Insert into archive table
    INSERT INTO deleted_sessions_archive (
        session_id,
        sender_id,
        receiver_id,
        receiver_email,
        sender_email,
        status,
        approach,
        message,
        file_name,
        file_size,
        created_at,
        deleted_by,
        deletion_reason,
        session_metadata
    ) VALUES (
        OLD.session_id,
        OLD.sender_id,
        OLD.receiver_id,
        OLD.receiver_email,
        OLD.sender_email,
        OLD.status,
        OLD.approach,
        OLD.message,
        OLD.file_name,
        OLD.file_size,
        OLD.created_at,
        COALESCE(current_setting('app.current_user_id', true)::UUID, OLD.sender_id),
        current_setting('app.deletion_reason', true),
        OLD.metadata
    );
    
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Attach trigger to sessions table
DROP TRIGGER IF EXISTS trigger_archive_session_before_delete ON sessions;
CREATE TRIGGER trigger_archive_session_before_delete
    BEFORE DELETE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION archive_session_before_delete();

-- ================================================
-- TRIGGER: Refresh Materialized View on Session Changes
-- Keep user session summary up to date
-- ================================================
CREATE OR REPLACE FUNCTION refresh_user_session_summary()
RETURNS TRIGGER AS $$
BEGIN
    -- Refresh materialized view concurrently (non-blocking)
    REFRESH MATERIALIZED VIEW CONCURRENTLY user_session_summary;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Create triggers for INSERT, UPDATE, DELETE on sessions
DROP TRIGGER IF EXISTS trigger_refresh_summary_insert ON sessions;
CREATE TRIGGER trigger_refresh_summary_insert
    AFTER INSERT ON sessions
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_user_session_summary();

DROP TRIGGER IF EXISTS trigger_refresh_summary_update ON sessions;
CREATE TRIGGER trigger_refresh_summary_update
    AFTER UPDATE ON sessions
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_user_session_summary();

DROP TRIGGER IF EXISTS trigger_refresh_summary_delete ON sessions;
CREATE TRIGGER trigger_refresh_summary_delete
    AFTER DELETE ON sessions
    FOR EACH STATEMENT
    EXECUTE FUNCTION refresh_user_session_summary();

-- ================================================
-- STORED PROCEDURE: Bulk Delete Sessions
-- Safely delete multiple sessions with validation
-- ================================================
CREATE OR REPLACE FUNCTION bulk_delete_sessions(
    p_session_ids UUID[],
    p_user_id UUID,
    p_is_admin BOOLEAN DEFAULT FALSE
)
RETURNS TABLE(
    session_id UUID,
    success BOOLEAN,
    error_message TEXT
) AS $$
DECLARE
    v_session_id UUID;
    v_sender_id UUID;
BEGIN
    -- Loop through each session ID
    FOREACH v_session_id IN ARRAY p_session_ids
    LOOP
        BEGIN
            -- Get session sender
            SELECT s.sender_id INTO v_sender_id
            FROM sessions s
            WHERE s.session_id = v_session_id;
            
            -- Check if session exists
            IF v_sender_id IS NULL THEN
                RETURN QUERY SELECT v_session_id, FALSE, 'Session not found'::TEXT;
                CONTINUE;
            END IF;
            
            -- Check authorization (only sender or admin can delete)
            IF NOT p_is_admin AND v_sender_id != p_user_id THEN
                RETURN QUERY SELECT v_session_id, FALSE, 'Not authorized to delete this session'::TEXT;
                CONTINUE;
            END IF;
            
            -- Delete the session (cascades automatically)
            DELETE FROM sessions WHERE sessions.session_id = v_session_id;
            
            -- Return success
            RETURN QUERY SELECT v_session_id, TRUE, NULL::TEXT;
            
        EXCEPTION WHEN OTHERS THEN
            -- Catch any errors and return them
            RETURN QUERY SELECT v_session_id, FALSE, SQLERRM::TEXT;
        END;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ================================================
-- STORED PROCEDURE: Clean Up Old Archived Sessions
-- Remove archived sessions older than retention period
-- ================================================
CREATE OR REPLACE FUNCTION cleanup_old_archived_sessions(
    p_retention_days INTEGER DEFAULT 90
)
RETURNS INTEGER AS $$
DECLARE
    v_deleted_count INTEGER;
BEGIN
    DELETE FROM deleted_sessions_archive
    WHERE deleted_at < CURRENT_TIMESTAMP - (p_retention_days || ' days')::INTERVAL;
    
    GET DIAGNOSTICS v_deleted_count = ROW_COUNT;
    
    RETURN v_deleted_count;
END;
$$ LANGUAGE plpgsql;

-- ================================================
-- INDEXES FOR PERFORMANCE
-- Additional indexes for session deletion queries
-- ================================================

-- Index for sender lookups (already exists in 02_sessions.sql but ensuring)
CREATE INDEX IF NOT EXISTS idx_sessions_sender_status ON sessions(sender_id, status);

-- Index for bulk operations
CREATE INDEX IF NOT EXISTS idx_sessions_sender_created ON sessions(sender_id, created_at DESC);

-- Index for cleanup operations
CREATE INDEX IF NOT EXISTS idx_sessions_expires_status ON sessions(expires_at, status) 
WHERE status IN ('PENDING', 'ACTIVE');

-- ================================================
-- COMMENTS
-- ================================================
COMMENT ON TABLE deleted_sessions_archive IS 'Archive of deleted sessions for audit and compliance';
COMMENT ON MATERIALIZED VIEW user_session_summary IS 'Aggregated session statistics per user for performance';
COMMENT ON FUNCTION archive_session_before_delete() IS 'Archive session data before deletion for audit trail';
COMMENT ON FUNCTION refresh_user_session_summary() IS 'Refresh materialized view when sessions change';
COMMENT ON FUNCTION bulk_delete_sessions(UUID[], UUID, BOOLEAN) IS 'Bulk delete sessions with authorization checks';
COMMENT ON FUNCTION cleanup_old_archived_sessions(INTEGER) IS 'Remove old archived sessions beyond retention period';
