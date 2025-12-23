# Session Creation Approaches - Key-Bridge

## Overview
Key-Bridge supports two different approaches for secure file transfer sessions:

### 1. OOB (Out-of-Band) Approach
**Security Level:** Highest
**Use Case:** Maximum security with split-key protection

#### How it works:
1. User creates a session with `approach: "oob"`
2. Session is created with receiver's email
3. Receiver **must be a registered user**
4. System generates session ID and splits the encryption key:
   - **Server Half:** Stored encrypted in database
   - **Client Half:** Sent to receiver via email (out-of-band)
5. Receiver must:
   - Login to the system
   - Use both session ID and client half key from email
   - Combined key decrypts the file

#### Benefits:
- Split-key security: Compromise of either database OR email alone is insufficient
- Receiver authentication required
- Audit trail of all access attempts

#### Limitations:
- Receiver must have an account
- Requires email access
- Slightly more complex user flow

### 2. Server Approach
**Security Level:** Standard
**Use Case:** Convenience, non-registered receivers, MITM simulation/testing

#### How it works:
1. User creates a session with `approach: "server"`
2. Session is created with receiver's email (registration optional)
3. Complete encryption key stored on server
4. Receiver can access with just session ID
5. Files are encrypted with AES-GCM and stored server-side

#### Benefits:
- Simpler user flow
- Works with non-registered receivers
- Immediate access with session ID only

#### Limitations:
- Single point of compromise (server database)
- Less suitable for highly sensitive data
- Can simulate MITM scenarios (for educational/testing purposes)

## File Storage & Limits

### Storage Configuration:
- **Total Server Storage:** 500 MB
- **Per-Request Limit:** 100 MB
- **Max Files Per Session:** 10 files
- **Supported Formats:** All common file types

### Encryption:
- **Algorithm:** AES-256-GCM (Authenticated Encryption)
- **Key Derivation:** HKDF-SHA256 from Diffie-Hellman shared secret
- **Nonce:** 96-bit random (12 bytes)
- **Authentication Tag:** 128-bit (16 bytes)

### File Metadata Stored:
- Original filename
- Encrypted size
- Content type
- SHA-256 checksum
- Nonce and authentication tag
- Upload timestamp
- Download tracking

## API Usage

### Creating an OOB Session:
```json
POST /sessions/create
{
  "receiver_email": "recipient@example.com",
  "sender_email": "sender@example.com",
  "approach": "oob",
  "message": "Here are the files",
  "expires_hours": 24
}
```

### Creating a Server Session:
```json
POST /sessions/create
{
  "receiver_email": "anyone@example.com",
  "sender_email": "sender@example.com",
  "approach": "server",
  "message": "Sharing files via server",
  "expires_hours": 48
}
```

## Database Schema Updates

The following columns were added to the `sessions` table:
- `sender_email` (VARCHAR 255) - Cached sender email for display
- `file_name` (VARCHAR 500) - Primary file name for quick reference  
- `file_size` (BIGINT) - Total size of all files
- `approach` (VARCHAR 20) - 'oob' or 'server'
- `metadata` (JSONB) - Additional session metadata

## Security Considerations

### OOB Approach:
✅ Recommended for sensitive data
✅ Defense in depth (split-key)
✅ Requires receiver authentication
✅ Email compromise alone insufficient

### Server Approach:
⚠️ Use for convenience or non-sensitive data
⚠️ Server compromise = full access
⚠️ Suitable for educational MITM demonstrations
⚠️ Lower security overhead

## Migration Applied
The application automatically applies database migrations on startup to ensure all required columns exist.
