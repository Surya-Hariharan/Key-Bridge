-- ================================================
-- Add Email Verification to Users Table
-- Migration for OTP-based email verification
-- ================================================

-- Add email_verified column to users table
ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN DEFAULT FALSE NOT NULL;

-- Add index for email verification status
CREATE INDEX IF NOT EXISTS idx_users_email_verified ON users(email_verified);

-- Comment
COMMENT ON COLUMN users.email_verified IS 'Email verification status - users must verify email via OTP to login';

-- Update existing users to verified (backward compatibility)
UPDATE users SET email_verified = TRUE WHERE email_verified = FALSE;
