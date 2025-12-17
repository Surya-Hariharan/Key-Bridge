-- Cryptographic enforcement schema
-- Diffie-Hellman keys and Variable Round Hash records for tamper detection

-- DH keys table - stores public keys only (never private keys)
CREATE TABLE IF NOT EXISTS dh_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    public_a BYTEA NOT NULL,  -- Sender's public key (32 bytes for X25519)
    public_b BYTEA,  -- Receiver's public key (32 bytes, NULL until receiver generates)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Ensure one DH key record per session
    UNIQUE(session_id)
);

-- Variable Round Hash records for tamper detection
CREATE TABLE IF NOT EXISTS vrh_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    hash_value TEXT NOT NULL,  -- Hex-encoded VRH hash
    rounds INTEGER NOT NULL,  -- Number of hash rounds used
    input_metadata JSONB NOT NULL,  -- Metadata about what was hashed (for verification)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    validated_at TIMESTAMP WITH TIME ZONE,  -- NULL until validation succeeds
    validation_attempts INTEGER DEFAULT 0,
    last_validation_at TIMESTAMP WITH TIME ZONE,
    
    -- Ensure one VRH record per session
    UNIQUE(session_id),
    
    -- Validation must happen within reasonable time
    CONSTRAINT reasonable_rounds CHECK (rounds > 0 AND rounds <= 10000)
);

-- Indexes for performance
CREATE INDEX idx_dh_keys_session ON dh_keys(session_id);
CREATE INDEX idx_vrh_records_session ON vrh_records(session_id);
CREATE INDEX idx_vrh_validated ON vrh_records(validated_at) WHERE validated_at IS NOT NULL;
CREATE INDEX idx_vrh_unvalidated ON vrh_records(session_id) WHERE validated_at IS NULL;

-- Trigger to update updated_at timestamp on dh_keys
CREATE OR REPLACE FUNCTION update_dh_keys_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_dh_keys_updated_at
    BEFORE UPDATE ON dh_keys
    FOR EACH ROW
    EXECUTE FUNCTION update_dh_keys_updated_at();

-- Function to check if session has valid crypto setup
CREATE OR REPLACE FUNCTION session_crypto_ready(p_session_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
    v_has_keys BOOLEAN;
    v_has_vrh BOOLEAN;
    v_vrh_validated BOOLEAN;
BEGIN
    -- Check if DH keys exist (both public keys present)
    SELECT EXISTS(
        SELECT 1 FROM dh_keys 
        WHERE session_id = p_session_id 
        AND public_a IS NOT NULL 
        AND public_b IS NOT NULL
    ) INTO v_has_keys;
    
    -- Check if VRH exists and is validated
    SELECT 
        EXISTS(SELECT 1 FROM vrh_records WHERE session_id = p_session_id),
        COALESCE((SELECT validated_at IS NOT NULL FROM vrh_records WHERE session_id = p_session_id), FALSE)
    INTO v_has_vrh, v_vrh_validated;
    
    -- Session is crypto-ready if both keys exist and VRH is validated
    RETURN v_has_keys AND v_has_vrh AND v_vrh_validated;
END;
$$ LANGUAGE plpgsql;

-- Function to block session if VRH validation fails
CREATE OR REPLACE FUNCTION block_session_on_vrh_failure(p_session_id UUID)
RETURNS VOID AS $$
BEGIN
    -- Update session status to SUSPENDED with tamper detection reason
    UPDATE sessions
    SET status = 'SUSPENDED',
        suspended_at = NOW(),
        suspension_reason = 'VRH validation failed - potential tampering detected'
    WHERE session_id = p_session_id
    AND status NOT IN ('SUSPENDED', 'EXPIRED', 'COMPLETED');
    
    -- Log to audit trail
    INSERT INTO audit_logs (
        id, session_id, action, resource_type, 
        status, metadata, created_at
    ) VALUES (
        gen_random_uuid(),
        p_session_id,
        'VRH_VALIDATION_FAILED',
        'session',
        'FAILURE',
        jsonb_build_object(
            'reason', 'VRH hash mismatch - tampering detected',
            'blocked', TRUE
        ),
        NOW()
    );
END;
$$ LANGUAGE plpgsql;

-- Comments for documentation
COMMENT ON TABLE dh_keys IS 'Stores Diffie-Hellman public keys for session key agreement. Private keys are NEVER stored.';
COMMENT ON TABLE vrh_records IS 'Variable Round Hash records for detecting tampering in DH exchange and session metadata.';
COMMENT ON COLUMN dh_keys.public_a IS 'Sender''s X25519 public key (32 bytes)';
COMMENT ON COLUMN dh_keys.public_b IS 'Receiver''s X25519 public key (32 bytes, populated when receiver joins)';
COMMENT ON COLUMN vrh_records.hash_value IS 'Hex-encoded VRH hash computed over public keys and session metadata';
COMMENT ON COLUMN vrh_records.rounds IS 'Number of hash iterations used in VRH (variable for resistance)';
COMMENT ON COLUMN vrh_records.input_metadata IS 'JSON record of what was hashed for verification purposes';
COMMENT ON FUNCTION session_crypto_ready IS 'Checks if session has complete and validated cryptographic setup';
COMMENT ON FUNCTION block_session_on_vrh_failure IS 'Automatically suspends session and logs audit event when VRH validation fails';
