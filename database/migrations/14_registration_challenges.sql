CREATE TABLE IF NOT EXISTS registration_challenges (
    registration_id UUID PRIMARY KEY REFERENCES pending_registrations(id) ON DELETE CASCADE,
    verifier TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 5)
);

-- Existing plaintext challenges are no longer accepted; recipients can request a new code.
DELETE FROM otp_codes;
