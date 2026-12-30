-- The migration runner encrypts existing notes before removing their plaintext columns.
ALTER TABLE sessions
    ADD COLUMN note_ciphertext BYTEA,
    ADD COLUMN note_key_id TEXT,
    ADD CONSTRAINT sessions_note_key_pair
        CHECK ((note_ciphertext IS NULL) = (note_key_id IS NULL));

ALTER TABLE deleted_sessions_archive
    ADD COLUMN note_ciphertext BYTEA,
    ADD COLUMN note_key_id TEXT,
    ADD CONSTRAINT deleted_sessions_archive_note_key_pair
        CHECK ((note_ciphertext IS NULL) = (note_key_id IS NULL));

CREATE OR REPLACE FUNCTION archive_session_before_delete()
RETURNS TRIGGER AS $$
DECLARE
    v_deleted_by UUID;
    v_deletion_reason TEXT;
    v_files_metadata JSONB;
    v_total_files INTEGER;
    v_total_size BIGINT;
BEGIN
    -- Get deletion context from session variables
    BEGIN
        v_deleted_by := NULLIF(current_setting('app.current_user_id', TRUE), '')::UUID;
        v_deletion_reason := NULLIF(current_setting('app.deletion_reason', TRUE), '');
    EXCEPTION WHEN OTHERS THEN
        v_deleted_by := NULL;
        v_deletion_reason := 'System deletion';
    END;

    -- Gather file metadata
    SELECT
        COALESCE(jsonb_agg(jsonb_build_object(
            'file_id', f.file_id,
            'filename', f.filename,
            'file_size', f.file_size,
            'content_type', f.content_type,
            'uploaded_at', f.uploaded_at
        )), '[]'::JSONB),
        COUNT(*),
        COALESCE(SUM(f.file_size), 0)
    INTO v_files_metadata, v_total_files, v_total_size
    FROM files f
    WHERE f.session_id = OLD.session_id;

    -- Insert into archive
    INSERT INTO deleted_sessions_archive (
        session_id,
        sender_id,
        receiver_id,
        receiver_email,
        sender_email,
        status,
        approach,
        note_ciphertext,
        note_key_id,
        file_name,
        file_size,
        created_at,
        deleted_by,
        deletion_reason,
        files_metadata,
        total_files,
        total_size,
        download_count
    ) VALUES (
        OLD.session_id,
        OLD.sender_id,
        OLD.receiver_id,
        OLD.receiver_email,
        OLD.sender_email,
        OLD.status,
        OLD.approach,
        OLD.note_ciphertext,
        OLD.note_key_id,
        OLD.file_name,
        OLD.file_size,
        OLD.created_at,
        v_deleted_by,
        v_deletion_reason,
        v_files_metadata,
        v_total_files,
        v_total_size,
        OLD.download_count
    );

    RETURN OLD;
END;
$$ LANGUAGE plpgsql;
