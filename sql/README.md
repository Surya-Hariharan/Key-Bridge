# Key-Bridge Database Schema

## Overview
This directory contains the complete PostgreSQL database schema for the Key-Bridge secure file transfer system. The schema is organized into 7 modular SQL files plus a master initialization script.

## Quick Start

### Initial Setup
```powershell
# Run the master initialization script
psql -U postgres -d keybridge -f sql/init_database.sql
```

### Reset Database (Drop All Tables)
```powershell
# Drop all tables to start fresh
psql -U postgres -d keybridge -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
```

## File Structure

| File | Purpose | Dependencies |
|------|---------|--------------|
| **init_database.sql** | Master script - runs all migrations in order | All files below |
| **001_init_database.sql** | Extensions (uuid-ossp, pgcrypto) and custom types | None |
| **002_users_table.sql** | Users and refresh_tokens tables | 001 |
| **003_sessions_table.sql** | Sessions table with file transfer metadata | 001, 002 |
| **004_audit_logs.sql** | Comprehensive audit logging | 001, 002, 003 |
| **005_functions.sql** | Stored procedures and business logic | 001-004 |
| **006_triggers.sql** | Automated triggers | 001-005 |
| **007_seed_data.sql** | Default admin user and demo data | 001-006 |
| **008_crypto_tables.sql** | Cryptographic tables (DH keys, VRH, files, split keys) | 001-006 |

## Database Schema

### Tables

#### `users`
- **Purpose**: User authentication and authorization
- **Key Fields**: 
  - `id` (UUID, PK)
  - `email` (unique, lowercase enforced)
  - `name` (display name)
  - `password_hash` (Argon2id)
  - `role` (NORMAL_USER or ADMIN)
  - `is_active` (account status)
- **Indexes**: email, role, is_active, created_at

#### `refresh_tokens`
- **Purpose**: JWT refresh token management
- **Key Fields**:
  - `id` (UUID, PK)
  - `user_id` (FK → users)
  - `token` (unique)
  - `expires_at`
  - `revoked` (for logout/security)
- **Indexes**: user_id, token, expires_at, revoked

#### `sessions`
- **Purpose**: Secure file transfer sessions
- **Key Fields**:
  - `session_id` (UUID, PK)
  - `sender_id` (FK → users)
  - `receiver_id` (FK → users, nullable)
  - `sender_email` (for notifications)
  - `receiver_email` (required)
  - `status` (PENDING, ACTIVE, SUSPENDED, EXPIRED, COMPLETED, FAILED)
  - `message` (sender note to receiver)
  - `metadata` (JSONB - stores files array and key_share)
  - `expires_at` (auto-expiry timestamp)
- **Constraints**:
  - Max 5 files per session
  - 50MB total size limit
  - Expires_at must be after created_at
- **Indexes**: Multiple indexes for efficient querying

#### `audit_logs`
- **Purpose**: Immutable audit trail for security and compliance
- **Key Fields**:
  - `id` (UUID, PK)
  - `user_id` (FK → users, nullable)
  - `session_id` (FK → sessions, nullable)
  - `action` (predefined list)
  - `resource_type` (session, user, file, token, system)
  - `status` (SUCCESS, FAILURE, WARNING, INFO)
  - `ip_address` (client IP)
  - `user_agent` (client identification)
  - `metadata` (JSONB - additional context)
- **Indexes**: Comprehensive indexes for security analysis

#### `dh_keys`
- **Purpose**: X25519 Diffie-Hellman public key storage
- **Key Fields**:
  - `id` (UUID, PK)
  - `session_id` (FK → sessions, unique)
  - `public_a` (sender's 32-byte public key)
  - `public_b` (receiver's 32-byte public key, nullable)
- **Security**: Private keys NEVER stored

#### `vrh_records`
- **Purpose**: Variable Round Hash for tamper detection
- **Key Fields**:
  - `id` (UUID, PK)
  - `session_id` (FK → sessions, unique)
  - `hash_value` (VRH result)
  - `rounds` (100-10,000 SHA-256 rounds)
  - `validated_at` (validation timestamp)

#### `encrypted_files`
- **Purpose**: AES-256-GCM encrypted file metadata
- **Key Fields**:
  - `id` (UUID, PK)
  - `session_id` (FK → sessions)
  - `file_path`, `original_filename`
  - `nonce` (12 bytes), `tag` (16 bytes)
  - `checksum_sha256` (integrity check)
  - `max_downloads`, `download_count`

#### `key_fragments`
- **Purpose**: Split-key storage for two-factor security
- **Key Fields**:
  - `id` (UUID, PK)
  - `session_id` (FK → sessions)
  - `server_half_encrypted` (encrypted AES key half)
  - `client_half_recipient_email` (OOB email recipient)
  - `is_used`, `is_expired`, `is_revoked`

#### `oob_deliveries`
- **Purpose**: Out-of-Band email delivery tracking
- **Key Fields**:
  - `id` (UUID, PK)
  - `session_id` (FK → sessions)
  - `recipient_email`
  - `key_fragment_hash` (SHA-256 of client half)
  - `sent_at`, `delivered_at`, `opened_at`
  - `retry_count`, `max_retries`

### Custom Types

#### `user_role`
- `NORMAL_USER` - Standard user permissions
- `ADMIN` - Elevated administrative privileges

#### `session_status`
- `PENDING` - Session created, waiting for receiver
- `ACTIVE` - Both parties joined, transfer in progress
- `SUSPENDED` - Session paused by admin/system
- `EXPIRED` - Session time limit reached
- `COMPLETED` - Transfer successful
- `FAILED` - Transfer failed

### Functions

| Function | Purpose | Returns |
|----------|---------|---------|
| `update_updated_at_column()` | Auto-update updated_at timestamp | TRIGGER |
| `expire_old_sessions()` | Mark expired sessions as EXPIRED | INTEGER (count) |
| `validate_session_files()` | Enforce file limits (5 files, 50MB) | TRIGGER |
| `log_session_status_change()` | Auto-log status changes to audit | TRIGGER |
| `clean_expired_refresh_tokens()` | Delete expired/revoked tokens | INTEGER (count) |

### Triggers

| Trigger | Table | Action | Purpose |
|---------|-------|--------|---------|
| `trigger_users_updated_at` | users | BEFORE UPDATE | Auto-update timestamp |
| `trigger_validate_session_files` | sessions | BEFORE INSERT/UPDATE | Enforce file limits |
| `trigger_session_status_change` | sessions | AFTER UPDATE | Log status changes |
| `trigger_dh_keys_updated_at` | dh_keys | BEFORE UPDATE | Auto-update timestamp |

## Default Credentials

**⚠️ WARNING: Change these passwords before production deployment!**

| User | Email | Password | Role |
|------|-------|----------|------|
| Admin | admin@keybridge.local | Admin@123 | ADMIN |
| Demo | demo@keybridge.local | Demo@123 | NORMAL_USER |

## Maintenance Operations

### Expire Old Sessions
```sql
-- Run manually or via cron job
SELECT expire_old_sessions();
```

### Clean Expired Tokens
```sql
-- Run manually or via cron job
SELECT clean_expired_refresh_tokens();
```

### View Recent Audit Logs
```sql
SELECT 
    action,
    resource_type,
    status,
    created_at
FROM audit_logs
ORDER BY created_at DESC
LIMIT 50;
```

### Check Active Sessions
```sql
SELECT 
    session_id,
    sender_email,
    receiver_email,
    status,
    expires_at
FROM sessions
WHERE status IN ('PENDING', 'ACTIVE')
ORDER BY created_at DESC;
```

## Security Considerations

1. **Password Hashing**: All passwords use Argon2id (change default seeds)
2. **Email Normalization**: All emails stored in lowercase
3. **File Validation**: Automatic validation via triggers (5 files max, 50MB total)
4. **Audit Logging**: Comprehensive tracking of all critical operations
5. **Session Expiry**: Automatic expiration via timestamp checks
6. **Token Management**: Revocation support for security events

## Schema Version
**Version**: 1.0  
**Last Updated**: December 21, 2025  
**PostgreSQL**: 12+ (tested on 14+)

## Migration Notes

- All migrations are idempotent where possible
- Use `init_database.sql` for fresh installations
- For updates, run individual migration files in order
- Always backup before running migrations in production

## Support

For issues or questions, refer to:
- Main project README: `/README.md`
- Backend documentation: `/backend/README.md`
- API documentation: `/docs/`
