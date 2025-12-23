-- Migration Script: Apply Session Deletion Enhancements
-- Run this script to add bulk deletion capabilities with audit trails
-- Date: 2024-01-20

\echo '==============================================='
\echo 'Starting Session Deletion Enhancements Migration'
\echo '==============================================='

-- Step 1: Create deleted_sessions_archive table if not exists
\echo 'Step 1: Creating deleted_sessions_archive table...'
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_tables WHERE tablename = 'deleted_sessions_archive') THEN
        CREATE TABLE deleted_sessions_archive (
            archive_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id UUID NOT NULL,
            sender_id UUID NOT NULL,
            receiver_id UUID,
            receiver_email TEXT,
            status session_status,
            approach TEXT,
            file_name TEXT,
            file_size_bytes BIGINT,
            encryption_algorithm TEXT,
            created_at TIMESTAMPTZ,
            expires_at TIMESTAMPTZ,
            completed_at TIMESTAMPTZ,
            deleted_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            deleted_by UUID NOT NULL,
            deletion_reason TEXT,
            session_metadata JSONB
        );
        
        CREATE INDEX idx_deleted_sessions_archive_session_id ON deleted_sessions_archive(session_id);
        CREATE INDEX idx_deleted_sessions_archive_sender_id ON deleted_sessions_archive(sender_id);
        CREATE INDEX idx_deleted_sessions_archive_deleted_at ON deleted_sessions_archive(deleted_at);
        CREATE INDEX idx_deleted_sessions_archive_deleted_by ON deleted_sessions_archive(deleted_by);
        
        RAISE NOTICE 'Created deleted_sessions_archive table with indexes';
    ELSE
        RAISE NOTICE 'Table deleted_sessions_archive already exists';
    END IF;
END $$;

-- Step 2: Create user_session_summary materialized view
\echo 'Step 2: Creating user_session_summary materialized view...'
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_matviews WHERE matviewname = 'user_session_summary') THEN
        CREATE MATERIALIZED VIEW user_session_summary AS
        SELECT 
            u.user_id,
            u.email,
            COUNT(DISTINCT CASE WHEN s.sender_id = u.user_id THEN s.session_id END) as sessions_created,
            COUNT(DISTINCT CASE WHEN s.receiver_id = u.user_id THEN s.session_id END) as sessions_received,
            COUNT(DISTINCT CASE WHEN s.status = 'ACTIVE' THEN s.session_id END) as active_sessions,
            COUNT(DISTINCT CASE WHEN s.status = 'PENDING' THEN s.session_id END) as pending_sessions,
            COUNT(DISTINCT CASE WHEN s.status = 'COMPLETED' THEN s.session_id END) as completed_sessions,
            MAX(CASE WHEN s.sender_id = u.user_id THEN s.created_at END) as last_session_created_at,
            SUM(CASE WHEN s.sender_id = u.user_id THEN f.file_size_bytes ELSE 0 END) as total_bytes_sent
        FROM users u
        LEFT JOIN sessions s ON u.user_id = s.sender_id OR u.user_id = s.receiver_id
        LEFT JOIN files f ON s.session_id = f.session_id
        GROUP BY u.user_id, u.email;
        
        CREATE UNIQUE INDEX idx_user_session_summary_user_id ON user_session_summary(user_id);
        
        RAISE NOTICE 'Created user_session_summary materialized view with index';
    ELSE
        RAISE NOTICE 'Materialized view user_session_summary already exists';
    END IF;
END $$;

-- Step 3: Create trigger function for archiving sessions before deletion
\echo 'Step 3: Creating archive trigger function...'
CREATE OR REPLACE FUNCTION archive_session_before_delete()
RETURNS TRIGGER AS $$
DECLARE
    v_deleted_by UUID;
    v_deletion_reason TEXT;
    v_file_info RECORD;
BEGIN
    -- Get deletion context from session variables
    BEGIN
        v_deleted_by := current_setting('app.current_user_id', true)::UUID;
    EXCEPTION WHEN OTHERS THEN
        v_deleted_by := NULL;
    END;
    
    BEGIN
        v_deletion_reason := current_setting('app.deletion_reason', true);
    EXCEPTION WHEN OTHERS THEN
        v_deletion_reason := 'Deletion reason not specified';
    END;
    
    -- Get file information if exists
    SELECT file_name, file_size_bytes, encryption_algorithm
    INTO v_file_info
    FROM files
    WHERE session_id = OLD.session_id
    LIMIT 1;
    
    -- Insert into archive
    INSERT INTO deleted_sessions_archive (
        session_id,
        sender_id,
        receiver_id,
        receiver_email,
        status,
        approach,
        file_name,
        file_size_bytes,
        encryption_algorithm,
        created_at,
        expires_at,
        completed_at,
        deleted_by,
        deletion_reason,
        session_metadata
    ) VALUES (
        OLD.session_id,
        OLD.sender_id,
        OLD.receiver_id,
        OLD.receiver_email,
        OLD.status,
        OLD.approach,
        v_file_info.file_name,
        v_file_info.file_size_bytes,
        v_file_info.encryption_algorithm,
        OLD.created_at,
        OLD.expires_at,
        OLD.completed_at,
        v_deleted_by,
        v_deletion_reason,
        jsonb_build_object(
            'max_downloads', OLD.max_downloads,
            'download_count', OLD.download_count
        )
    );
    
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Step 4: Create trigger for archiving
\echo 'Step 4: Creating archive trigger...'
DROP TRIGGER IF EXISTS trigger_archive_session_before_delete ON sessions;
CREATE TRIGGER trigger_archive_session_before_delete
    BEFORE DELETE ON sessions
    FOR EACH ROW
    EXECUTE FUNCTION archive_session_before_delete();

-- Step 5: Create trigger function for refreshing materialized view
\echo 'Step 5: Creating refresh trigger function...'
CREATE OR REPLACE FUNCTION refresh_user_session_summary()
RETURNS TRIGGER AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY user_session_summary;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Step 6: Create triggers for refreshing materialized view
\echo 'Step 6: Creating refresh triggers...'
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

-- Step 7: Create bulk delete stored procedure
\echo 'Step 7: Creating bulk_delete_sessions procedure...'
CREATE OR REPLACE FUNCTION bulk_delete_sessions(
    p_session_ids UUID[],
    p_user_id UUID,
    p_is_admin BOOLEAN DEFAULT FALSE
)
RETURNS TABLE(session_id UUID, success BOOLEAN, error_message TEXT) AS $$
DECLARE
    v_session_id UUID;
    v_sender_id UUID;
    v_status session_status;
BEGIN
    -- Process each session
    FOREACH v_session_id IN ARRAY p_session_ids
    LOOP
        -- Get session details
        SELECT s.sender_id, s.status
        INTO v_sender_id, v_status
        FROM sessions s
        WHERE s.session_id = v_session_id;
        
        -- Check if session exists
        IF v_sender_id IS NULL THEN
            session_id := v_session_id;
            success := FALSE;
            error_message := 'Session not found';
            RETURN NEXT;
            CONTINUE;
        END IF;
        
        -- Authorization check
        IF NOT p_is_admin AND v_sender_id != p_user_id THEN
            session_id := v_session_id;
            success := FALSE;
            error_message := 'Not authorized - only sender can delete';
            RETURN NEXT;
            CONTINUE;
        END IF;
        
        -- Delete session
        BEGIN
            DELETE FROM sessions WHERE sessions.session_id = v_session_id;
            
            session_id := v_session_id;
            success := TRUE;
            error_message := NULL;
            RETURN NEXT;
        EXCEPTION WHEN OTHERS THEN
            session_id := v_session_id;
            success := FALSE;
            error_message := SQLERRM;
            RETURN NEXT;
        END;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- Step 8: Create cleanup procedure for old archived sessions
\echo 'Step 8: Creating cleanup procedure...'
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

-- Step 9: Create additional performance indexes
\echo 'Step 9: Creating performance indexes...'
CREATE INDEX IF NOT EXISTS idx_sessions_sender_status ON sessions(sender_id, status);
CREATE INDEX IF NOT EXISTS idx_sessions_receiver_status ON sessions(receiver_id, status) WHERE receiver_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at) WHERE status IN ('PENDING', 'ACTIVE');

-- Step 10: Grant permissions (adjust as needed)
\echo 'Step 10: Granting permissions...'
-- Uncomment and adjust if using specific database users
-- GRANT SELECT, INSERT ON deleted_sessions_archive TO your_app_user;
-- GRANT SELECT ON user_session_summary TO your_app_user;
-- GRANT EXECUTE ON FUNCTION bulk_delete_sessions TO your_app_user;
-- GRANT EXECUTE ON FUNCTION cleanup_old_archived_sessions TO your_app_user;

\echo '==============================================='
\echo 'Migration completed successfully!'
\echo '==============================================='
\echo ''
\echo 'Summary of changes:'
\echo '  - Created deleted_sessions_archive table with 4 indexes'
\echo '  - Created user_session_summary materialized view'
\echo '  - Created archive_session_before_delete() trigger function'
\echo '  - Created trigger_archive_session_before_delete trigger'
\echo '  - Created refresh_user_session_summary() trigger function'
\echo '  - Created 3 triggers for materialized view refresh'
\echo '  - Created bulk_delete_sessions() stored procedure'
\echo '  - Created cleanup_old_archived_sessions() procedure'
\echo '  - Created 3 performance indexes on sessions table'
\echo ''
\echo 'Next steps:'
\echo '  1. Test single session deletion'
\echo '  2. Test bulk session deletion'
\echo '  3. Verify archive table contains deleted session data'
\echo '  4. Check materialized view updates after deletions'
\echo '  5. Set up scheduled job for cleanup_old_archived_sessions(90)'
\echo '==============================================='
