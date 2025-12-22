-- ================================================
-- SECURITY LOGS TABLE
-- Security events, failed validations, and MITM detection
-- ================================================
-- Version: 2.0
-- Description: Log security events, suspicious activities, and attack attempts
-- ================================================

CREATE TABLE security_logs (
    -- Primary Key
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Event Classification
    event_type security_event_type NOT NULL,
    severity VARCHAR(20) DEFAULT 'MEDIUM' NOT NULL,
    
    -- Session/User Association
    session_id UUID REFERENCES sessions(session_id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    affected_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Event Details
    title VARCHAR(255) NOT NULL,
    description TEXT,
    details JSONB DEFAULT '{}'::JSONB,
    
    -- Network Context
    ip_address INET,
    user_agent TEXT,
    
    -- Detection Information
    detection_method VARCHAR(100),
    confidence_score NUMERIC(5,2),  -- 0.00 to 100.00
    
    -- Response Actions
    action_taken VARCHAR(100),
    auto_remediated BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Investigation
    investigated BOOLEAN DEFAULT FALSE NOT NULL,
    investigated_at TIMESTAMP WITH TIME ZONE,
    investigated_by UUID REFERENCES users(id) ON DELETE SET NULL,
    investigation_notes TEXT,
    
    -- Status
    resolved BOOLEAN DEFAULT FALSE NOT NULL,
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolution_notes TEXT,
    
    -- Timestamp
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT security_logs_severity_valid CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    CONSTRAINT security_logs_confidence_valid CHECK (confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 100))
);

-- DH Key Exchange Security Table
CREATE TABLE dh_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID UNIQUE NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- DH Public Keys (private keys NEVER stored)
    public_a BYTEA NOT NULL,  -- Sender's public key (32 bytes for X25519)
    public_b BYTEA,            -- Receiver's public key (NULL until receiver joins)
    
    -- Exchange Method (for MITM demonstration)
    exchange_method exchange_method DEFAULT 'INSECURE' NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT dh_keys_public_a_valid CHECK (LENGTH(public_a) = 32),
    CONSTRAINT dh_keys_public_b_valid CHECK (public_b IS NULL OR LENGTH(public_b) = 32)
);

-- VRH (Variable Round Hash) Records for tamper detection
CREATE TABLE vrh_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID UNIQUE NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    
    -- VRH Data
    hash_value TEXT NOT NULL,
    rounds INTEGER NOT NULL,
    input_metadata JSONB DEFAULT '{}'::JSONB,
    
    -- Validation Status
    validated_at TIMESTAMP WITH TIME ZONE,
    validation_attempts INTEGER DEFAULT 0 NOT NULL,
    last_validation_at TIMESTAMP WITH TIME ZONE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Constraints
    CONSTRAINT vrh_rounds_valid CHECK (rounds >= 100 AND rounds <= 10000),
    CONSTRAINT vrh_validation_attempts_positive CHECK (validation_attempts >= 0)
);

-- Indexes for performance
CREATE INDEX idx_security_logs_event_type ON security_logs(event_type);
CREATE INDEX idx_security_logs_severity ON security_logs(severity);
CREATE INDEX idx_security_logs_session_id ON security_logs(session_id);
CREATE INDEX idx_security_logs_user_id ON security_logs(user_id);
CREATE INDEX idx_security_logs_created_at ON security_logs(created_at DESC);
CREATE INDEX idx_security_logs_unresolved ON security_logs(resolved, severity, created_at DESC) WHERE resolved = FALSE;
CREATE INDEX idx_security_logs_uninvestigated ON security_logs(investigated, severity, created_at DESC) WHERE investigated = FALSE;
CREATE INDEX idx_security_logs_details ON security_logs USING GIN(details);

CREATE INDEX idx_dh_keys_session_id ON dh_keys(session_id);
CREATE INDEX idx_dh_keys_exchange_method ON dh_keys(exchange_method);

CREATE INDEX idx_vrh_records_session_id ON vrh_records(session_id);
CREATE INDEX idx_vrh_records_validated ON vrh_records(validated_at) WHERE validated_at IS NOT NULL;

-- Comments
COMMENT ON TABLE security_logs IS 'Security events, failed validations, and potential attack attempts';
COMMENT ON COLUMN security_logs.event_type IS 'Type of security event: FAILED_LOGIN, MITM_ATTEMPT, VRH_FAILURE, etc.';
COMMENT ON COLUMN security_logs.severity IS 'Event severity: LOW, MEDIUM, HIGH, or CRITICAL';
COMMENT ON COLUMN security_logs.confidence_score IS 'Detection confidence percentage (0-100)';
COMMENT ON COLUMN security_logs.auto_remediated IS 'Whether the system automatically took corrective action';

COMMENT ON TABLE dh_keys IS 'Diffie-Hellman public keys for session encryption';
COMMENT ON COLUMN dh_keys.exchange_method IS 'SECURE_EMAIL (MITM-resistant) or INSECURE (MITM-prone for demo)';

COMMENT ON TABLE vrh_records IS 'Variable Round Hash records for tamper detection';
COMMENT ON COLUMN vrh_records.rounds IS 'Number of hash rounds (100-10000) for proof-of-work';
