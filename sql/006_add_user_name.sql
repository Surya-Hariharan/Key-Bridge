-- ================================================
-- Migration: Add name column to users table
-- Date: 2025-12-20
-- ================================================

-- Add name column to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS name VARCHAR(128);

-- Add comment
COMMENT ON COLUMN users.name IS 'User display name (optional)';

-- Update existing users to have NULL name (they can set it later)
-- No default value, allowing users to set their own name

