-- ================================================
-- Add Key Exchange Method Tracking
-- Track whether DH public keys were sent via secure (email) or insecure channel
-- ================================================
-- Version: 1.0
-- Description: Add exchange_method column to dh_keys table for security audit
-- ================================================

-- Add exchange_method column to dh_keys table
ALTER TABLE dh_keys 
ADD COLUMN exchange_method VARCHAR(20) DEFAULT 'INSECURE' NOT NULL
CHECK (exchange_method IN ('SECURE_EMAIL', 'INSECURE'));

-- Add index for querying by exchange method
CREATE INDEX idx_dh_keys_exchange_method ON dh_keys(exchange_method);

-- Add comment
COMMENT ON COLUMN dh_keys.exchange_method IS 'Method used for key exchange: SECURE_EMAIL (sent via email) or INSECURE (MITM-prone)';

-- Create view for security audit
CREATE OR REPLACE VIEW v_key_exchange_security AS
SELECT 
    dk.id,
    dk.session_id,
    dk.exchange_method,
    dk.created_at,
    dk.updated_at,
    s.sender_id,
    s.receiver_email,
    s.status as session_status,
    CASE 
        WHEN dk.exchange_method = 'SECURE_EMAIL' THEN 'Low Risk'
        WHEN dk.exchange_method = 'INSECURE' THEN 'High Risk (MITM Possible)'
        ELSE 'Unknown'
    END as security_risk_level
FROM dh_keys dk
INNER JOIN sessions s ON dk.session_id = s.session_id;

COMMENT ON VIEW v_key_exchange_security IS 'Security audit view showing key exchange methods and risk levels';
