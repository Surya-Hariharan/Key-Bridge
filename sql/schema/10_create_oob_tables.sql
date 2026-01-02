-- ============================================================================
-- OOB (Out-of-Band) Key Fragment Storage
-- ============================================================================
-- 
-- This table stores split key fragments for OOB sessions.
-- 
-- Security Model:
-- - Session key derived from DH shared secret is split into two fragments
-- - Fragment A: Stored here (primary channel)
-- - Fragment B: Sent via email (OOB channel)
-- - Both fragments required to reconstruct session key
-- - Even if MITM compromises DH exchange, attacker only gets one fragment
-- - Fragments have time-based expiration and single-use semantics
--
-- ============================================================================

CREATE TABLE IF NOT EXISTS oob_key_fragments (
    id SERIAL PRIMARY KEY,
    session_id UUID NOT NULL,
    file_id UUID NOT NULL,
    
    -- Fragment A: Stored in primary channel (database)
    -- Base64-encoded, random bytes XORed with session key
    fragment_a TEXT NOT NULL,
    
    -- Hash of Fragment B for verification (don't store plaintext)
    -- Fragment B is sent via OOB email
    fragment_b_hash VARCHAR(64) NOT NULL,
    
    -- OOB delivery tracking
    oob_sent BOOLEAN DEFAULT FALSE,
    oob_sent_at TIMESTAMP WITH TIME ZONE,
    
    -- Single-use semantics: fragments can only be accessed once
    oob_accessed BOOLEAN DEFAULT FALSE,
    oob_accessed_at TIMESTAMP WITH TIME ZONE,
    
    -- Revocation support
    revoked BOOLEAN DEFAULT FALSE,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,
    
    -- Timing and expiration
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Foreign keys
    CONSTRAINT fk_session
        FOREIGN KEY (session_id)
        REFERENCES sessions(session_id)
        ON DELETE CASCADE,
    
    CONSTRAINT fk_file
        FOREIGN KEY (file_id)
        REFERENCES files(file_id)
        ON DELETE CASCADE
);

-- ============================================================================
-- Indexes for Performance
-- ============================================================================

-- Primary lookup: by session_id
CREATE INDEX idx_oob_fragments_session 
    ON oob_key_fragments(session_id);

-- Lookup by file
CREATE INDEX idx_oob_fragments_file 
    ON oob_key_fragments(file_id);

-- Find fragments that need OOB delivery
CREATE INDEX idx_oob_fragments_pending_delivery 
    ON oob_key_fragments(oob_sent, created_at) 
    WHERE oob_sent = FALSE AND revoked = FALSE;

-- Find expired fragments for cleanup
CREATE INDEX idx_oob_fragments_expired 
    ON oob_key_fragments(expires_at) 
    WHERE oob_accessed = FALSE AND revoked = FALSE;

-- Find fragments that were accessed
CREATE INDEX idx_oob_fragments_accessed 
    ON oob_key_fragments(oob_accessed_at);

-- ============================================================================
-- Comments
-- ============================================================================

COMMENT ON TABLE oob_key_fragments IS 
'Stores key fragments for OOB sessions. Fragment A is stored here, Fragment B is sent via email. Both required to reconstruct session key.';

COMMENT ON COLUMN oob_key_fragments.fragment_a IS 
'Base64-encoded Fragment A (random bytes). Stored in primary channel.';

COMMENT ON COLUMN oob_key_fragments.fragment_b_hash IS 
'SHA256 hash of Fragment B for verification. Fragment B is sent via email (OOB channel).';

COMMENT ON COLUMN oob_key_fragments.oob_sent IS 
'Whether Fragment B was successfully sent via OOB email.';

COMMENT ON COLUMN oob_key_fragments.oob_accessed IS 
'Whether fragments were accessed for key reconstruction (single-use).';

COMMENT ON COLUMN oob_key_fragments.revoked IS 
'Whether fragments have been revoked (e.g., due to security concern).';

COMMENT ON COLUMN oob_key_fragments.expires_at IS 
'Expiration time for fragments. Typically 1 hour from creation.';
