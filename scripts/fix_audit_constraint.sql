-- Fix audit_logs status constraint to allow 'UNAUTHORIZED' status
-- Run this to update your existing database

ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS audit_logs_status_valid;

ALTER TABLE audit_logs 
ADD CONSTRAINT audit_logs_status_valid 
CHECK (status IN ('SUCCESS', 'FAILURE', 'PENDING', 'ERROR', 'UNAUTHORIZED'));
