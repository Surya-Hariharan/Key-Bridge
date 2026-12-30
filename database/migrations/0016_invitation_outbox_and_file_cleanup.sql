CREATE TABLE IF NOT EXISTS transfer_storage_deletions (
    file_id UUID PRIMARY KEY,
    file_path TEXT NOT NULL,
    size_bytes BIGINT NOT NULL
);

CREATE OR REPLACE FUNCTION enqueue_transfer_storage_deletion() RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO transfer_storage_deletions (file_id, file_path, size_bytes)
    VALUES (OLD.id, OLD.file_path, OLD.encrypted_size_bytes)
    ON CONFLICT (file_id) DO NOTHING;
    RETURN OLD;
END;
$$;

DROP TRIGGER IF EXISTS encrypted_file_storage_delete ON encrypted_files;
CREATE TRIGGER encrypted_file_storage_delete
    AFTER DELETE ON encrypted_files FOR EACH ROW
    EXECUTE FUNCTION enqueue_transfer_storage_deletion();

CREATE TABLE IF NOT EXISTS transfer_email_outbox (
    session_id UUID PRIMARY KEY REFERENCES sessions(session_id) ON DELETE CASCADE,
    invitation_envelope BYTEA,
    wrapping_key_id TEXT NOT NULL,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    delivered_at TIMESTAMPTZ
);
