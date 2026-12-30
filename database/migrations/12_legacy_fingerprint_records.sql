-- ============================================================================
-- Fingerprint Verification Tables (Novelty MITM Detection)
-- ============================================================================
-- 
-- This table stores fingerprint verification data for the "Novelty" approach.
-- 
-- Security Model:
-- - After DH key exchange, both parties compute:
--   FP = Truncate(Hash(K || Nonce_A || Nonce_B || Session_ID || Algorithm_ID))
-- - Fingerprint is displayed to both parties for OOB verification
-- - If MITM exists, K_Alice ≠ K_Bob, therefore FP_Alice ≠ FP_Bob
-- - Active attack detectability: MITM cannot force fingerprint match
--
-- This provides detection, not prevention. Session is aborted on mismatch.
--
-- ============================================================================

CREATE TABLE IF NOT EXISTS fingerprint_verifications (
    id SERIAL PRIMARY KEY,
    session_id UUID NOT NULL UNIQUE,
    
    -- Fingerprint data (6 uppercase alphanumeric characters)
    fingerprint VARCHAR(8) NOT NULL,
    
    -- Nonces for replay protection (16 bytes each, base64 encoded)
    nonce_sender TEXT NOT NULL,
    nonce_receiver TEXT,  -- Generated when receiver joins
    
    -- Protocol versioning for downgrade attack prevention
    algorithm_id VARCHAR(32) DEFAULT 'KeyBridge-v1',
    
    -- Verification status tracking
    -- Both parties should verify fingerprint matches via OOB channel
    sender_verified BOOLEAN DEFAULT FALSE,
    sender_verified_at TIMESTAMP WITH TIME ZONE,
    receiver_verified BOOLEAN DEFAULT FALSE,
    receiver_verified_at TIMESTAMP WITH TIME ZONE,
    
    -- Fingerprint comparison result
    verification_complete BOOLEAN DEFAULT FALSE,
    verification_result VARCHAR(20),  -- 'MATCHED', 'MISMATCHED', 'EXPIRED'
    
    -- MITM detection tracking
    mitm_detected BOOLEAN DEFAULT FALSE,
    mitm_detected_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Foreign key
    CONSTRAINT fk_fp_session
        FOREIGN KEY (session_id)
        REFERENCES sessions(session_id)
        ON DELETE CASCADE
);

-- ============================================================================
-- Indexes for Performance
-- ============================================================================

-- Primary lookup by session_id
CREATE INDEX IF NOT EXISTS idx_fp_verifications_session 
    ON fingerprint_verifications(session_id);

-- Find pending verifications
CREATE INDEX IF NOT EXISTS idx_fp_verifications_pending 
    ON fingerprint_verifications(verification_complete, created_at) 
    WHERE verification_complete = FALSE;

-- Find expired verifications for cleanup
CREATE INDEX IF NOT EXISTS idx_fp_verifications_expired 
    ON fingerprint_verifications(expires_at) 
    WHERE verification_complete = FALSE;

-- Find MITM detection events for audit
CREATE INDEX IF NOT EXISTS idx_fp_verifications_mitm 
    ON fingerprint_verifications(mitm_detected, mitm_detected_at) 
    WHERE mitm_detected = TRUE;

-- ============================================================================
-- Comments
-- ============================================================================

COMMENT ON TABLE fingerprint_verifications IS 
'Stores fingerprint verification data for the Novelty MITM detection approach. Fingerprints are derived from DH shared secret + session parameters.';

COMMENT ON COLUMN fingerprint_verifications.fingerprint IS 
'6-character uppercase alphanumeric fingerprint derived from Hash(K || nonces || session_id || algorithm_id)';

COMMENT ON COLUMN fingerprint_verifications.nonce_sender IS 
'Sender nonce (16 random bytes, base64). Prevents replay attacks and ensures fingerprint uniqueness.';

COMMENT ON COLUMN fingerprint_verifications.nonce_receiver IS 
'Receiver nonce (16 random bytes, base64). Added when receiver generates their fingerprint.';

COMMENT ON COLUMN fingerprint_verifications.algorithm_id IS 
'Protocol version identifier. Prevents downgrade attacks and cross-version fingerprint reuse.';

COMMENT ON COLUMN fingerprint_verifications.mitm_detected IS 
'TRUE if fingerprint mismatch detected, indicating active MITM attack.';
