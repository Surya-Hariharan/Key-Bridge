ALTER TABLE encrypted_files
    ADD COLUMN IF NOT EXISTS wrapped_key BYTEA,
    ADD COLUMN IF NOT EXISTS wrapping_key_id TEXT;

ALTER TABLE sessions
    ADD COLUMN IF NOT EXISTS transfer_revoked_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS file_download_grants (
    token_hash TEXT PRIMARY KEY,
    file_id UUID NOT NULL REFERENCES encrypted_files(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    UNIQUE (file_id, user_id)
);
