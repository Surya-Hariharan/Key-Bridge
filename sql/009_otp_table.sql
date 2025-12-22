-- ================================================
-- OTP (One-Time Password) Table
-- Email Verification for User Registration
-- ================================================
-- Version: 1.0
-- Description: Store OTP codes for email verification during registration
-- ================================================

CREATE TABLE otp_codes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL,
    otp_code VARCHAR(6) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    is_used BOOLEAN DEFAULT FALSE NOT NULL,
    verified_at TIMESTAMP WITH TIME ZONE,
    attempts INT DEFAULT 0 NOT NULL,
    
    -- Constraints
    CONSTRAINT otp_codes_valid_code CHECK (otp_code ~ '^[0-9]{6}$'),
    CONSTRAINT otp_codes_expires_after_created CHECK (expires_at > created_at),
    CONSTRAINT otp_codes_max_attempts CHECK (attempts >= 0 AND attempts <= 5)
);

-- Indexes for OTP Codes
CREATE INDEX idx_otp_codes_email ON otp_codes(email);
CREATE INDEX idx_otp_codes_otp_code ON otp_codes(otp_code);
CREATE INDEX idx_otp_codes_expires_at ON otp_codes(expires_at);
CREATE INDEX idx_otp_codes_is_used ON otp_codes(is_used) WHERE is_used = FALSE;

-- Comments
COMMENT ON TABLE otp_codes IS 'One-Time Password codes for email verification during user registration';
COMMENT ON COLUMN otp_codes.email IS 'Email address for which OTP was generated';
COMMENT ON COLUMN otp_codes.otp_code IS '6-digit numeric OTP code';
COMMENT ON COLUMN otp_codes.expires_at IS 'OTP expiration timestamp (typically 10 minutes from creation)';
COMMENT ON COLUMN otp_codes.is_used IS 'Flag indicating if OTP has been successfully used';
COMMENT ON COLUMN otp_codes.verified_at IS 'Timestamp when OTP was successfully verified';
COMMENT ON COLUMN otp_codes.attempts IS 'Number of verification attempts (max 5)';

-- Function to clean up expired OTPs (run periodically)
CREATE OR REPLACE FUNCTION cleanup_expired_otps()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM otp_codes
    WHERE expires_at < CURRENT_TIMESTAMP
    OR (is_used = TRUE AND verified_at < CURRENT_TIMESTAMP - INTERVAL '24 hours');
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_expired_otps() IS 'Removes expired and old verified OTP codes';
