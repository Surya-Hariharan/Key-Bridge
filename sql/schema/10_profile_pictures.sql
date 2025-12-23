-- ================================================
-- PROFILE PICTURES AND AVATAR ENHANCEMENT
-- Add support for custom profile pictures and enhanced user profiles
-- ================================================
-- Version: 1.0
-- Description: Adds profile picture support and name fields to users table
-- ================================================

-- Add profile picture and name fields to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS profile_picture_url TEXT,
ADD COLUMN IF NOT EXISTS first_name VARCHAR(100),
ADD COLUMN IF NOT EXISTS last_name VARCHAR(100);

-- Create index for faster profile picture lookups
CREATE INDEX IF NOT EXISTS idx_users_profile_picture ON users(profile_picture_url) WHERE profile_picture_url IS NOT NULL;

-- Add constraints
ALTER TABLE users
ADD CONSTRAINT users_first_name_not_empty CHECK (first_name IS NULL OR LENGTH(TRIM(first_name)) > 0),
ADD CONSTRAINT users_last_name_not_empty CHECK (last_name IS NULL OR LENGTH(TRIM(last_name)) > 0);

-- Comments
COMMENT ON COLUMN users.profile_picture_url IS 'URL or path to user profile picture (supports uploads or Gmail profile picture)';
COMMENT ON COLUMN users.first_name IS 'User first name for personalization and avatar initials';
COMMENT ON COLUMN users.last_name IS 'User last name for avatar initials';

-- Create table for profile picture metadata (optional - for tracking uploads)
CREATE TABLE IF NOT EXISTS profile_pictures (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_current BOOLEAN DEFAULT TRUE NOT NULL,
    
    CONSTRAINT profile_pictures_file_size_positive CHECK (file_size > 0),
    CONSTRAINT profile_pictures_file_size_limit CHECK (file_size <= 5242880) -- 5MB limit
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_profile_pictures_user_id ON profile_pictures(user_id);
CREATE INDEX IF NOT EXISTS idx_profile_pictures_current ON profile_pictures(user_id, is_current) WHERE is_current = TRUE;

-- Comments
COMMENT ON TABLE profile_pictures IS 'Metadata for uploaded profile pictures';
COMMENT ON COLUMN profile_pictures.file_path IS 'Server file path to stored profile picture';
COMMENT ON COLUMN profile_pictures.file_size IS 'File size in bytes (max 5MB)';
COMMENT ON COLUMN profile_pictures.is_current IS 'Whether this is the active profile picture';
