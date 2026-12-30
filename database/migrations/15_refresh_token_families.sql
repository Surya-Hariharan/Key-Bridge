ALTER TABLE refresh_tokens ADD COLUMN IF NOT EXISTS family_id UUID;

UPDATE refresh_tokens
SET token = encode(digest(token, 'sha256'), 'hex'), revoked = TRUE, family_id = id
WHERE family_id IS NULL;

ALTER TABLE refresh_tokens ALTER COLUMN family_id SET NOT NULL;
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_family
    ON refresh_tokens (user_id, family_id) WHERE NOT revoked;
