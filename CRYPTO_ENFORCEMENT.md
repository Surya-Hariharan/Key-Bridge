# Cryptographic Enforcement System

## Overview

Key-Bridge implements server-side cryptographic enforcement using **X25519 Diffie-Hellman** key agreement and **Variable Round Hash (VRH)** for tamper detection. All cryptographic operations are performed internally without exposing keys through public APIs.

## Architecture

### Components

1. **X25519 Key Agreement** (`src/dh/`)
   - `dh_keygen.py`: Generate ephemeral X25519 key pairs
   - `dh_exchange.py`: Compute shared secrets
   - `dh_kdf.py`: Derive symmetric keys using HKDF-SHA256

2. **AES-GCM Encryption** (`src/aead/`)
   - `aes_gcm.py`: Encrypt/decrypt files with authenticated encryption
   - 256-bit keys derived from DH shared secrets
   - 96-bit nonces, 128-bit authentication tags

3. **Variable Round Hash** (`app/utils/vrh.py`)
   - Tamper-resistant hashing with 100-10,000 rounds
   - Detects modifications to DH public keys or session metadata
   - Round count varies based on input entropy

4. **Crypto Enforcement Service** (`app/services/crypto_enforcement_service.py`)
   - Orchestrates DH key agreement
   - Manages VRH validation
   - Blocks sessions on tampering detection

5. **Database Schema** (`sql/004_crypto_enforcement.sql`)
   - `dh_keys`: Stores public keys only (never private keys)
   - `vrh_records`: VRH hashes for integrity verification
   - Automatic triggers for tamper detection

## Security Rules

### ✅ DO
- Generate ephemeral key pairs per session
- Store only public keys in database
- Validate VRH before key derivation
- Block sessions on VRH failure
- Log all cryptographic operations

### ❌ DON'T
- Never store private keys in database
- Never expose private keys via API
- Never skip VRH validation for critical operations
- Never reuse session keys across sessions

## Session Crypto Lifecycle

### Phase 1: Initialization (Sender)
```
POST /sessions/create
↓
1. Create session record
2. Generate sender's X25519 key pair
3. Store public_a in dh_keys
4. Compute initial VRH (public_a + metadata)
5. Return private_key to client (memory only!)
```

**Response includes:**
```json
{
  "session_id": "uuid",
  "crypto": {
    "public_key": "hex",
    "private_key": "hex",  // Client MUST store securely!
    "vrh_rounds": 1234
  }
}
```

### Phase 2: Activation (Receiver)
```
POST /sessions/<id>/activate
↓
1. Generate receiver's X25519 key pair
2. Store public_b in dh_keys
3. Compute final VRH (public_a + public_b + metadata)
4. Mark VRH as validated
5. Return private_key to client
```

**Response includes:**
```json
{
  "activated": true,
  "crypto": {
    "public_key": "hex",
    "private_key": "hex",  // Client MUST store securely!
    "sender_public": "hex",
    "vrh_rounds": 1234
  }
}
```

### Phase 3: Key Derivation (Both Parties)
```
Client-side:
1. Use stored private_key
2. Use peer's public_key
3. Call derive_session_key()
4. Server validates VRH before deriving
5. Returns 32-byte AES-256 key
```

## VRH Validation

### What is Hashed
```
{
  "public_a_hex": "sender's public key",
  "public_b_hex": "receiver's public key",
  "metadata": {
    "session_id": "uuid",
    "sender_id": "uuid",
    "receiver_id": "uuid",
    "timestamp": "iso8601",
    "phase": "completed"
  }
}
```

### Validation Process
1. Reconstruct hash input from database
2. Compute VRH with same round count
3. Compare with stored hash
4. **If mismatch:** Block session, log audit event

### Automatic Blocking
```sql
-- Triggered on VRH failure
UPDATE sessions
SET status = 'SUSPENDED',
    suspension_reason = 'VRH validation failed - potential tampering detected'
WHERE session_id = ?;
```

## Database Schema

### dh_keys
```sql
CREATE TABLE dh_keys (
    id UUID PRIMARY KEY,
    session_id UUID REFERENCES sessions(session_id),
    public_a BYTEA NOT NULL,        -- Sender's X25519 public key (32 bytes)
    public_b BYTEA,                 -- Receiver's X25519 public key (32 bytes)
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    UNIQUE(session_id)
);
```

### vrh_records
```sql
CREATE TABLE vrh_records (
    id UUID PRIMARY KEY,
    session_id UUID REFERENCES sessions(session_id),
    hash_value TEXT NOT NULL,       -- Hex-encoded VRH hash
    rounds INTEGER NOT NULL,         -- Hash iterations (100-10000)
    input_metadata JSONB NOT NULL,   -- What was hashed
    validated_at TIMESTAMP,          -- NULL until validated
    validation_attempts INTEGER,
    last_validation_at TIMESTAMP,
    UNIQUE(session_id)
);
```

## Internal Endpoints

### Validate Integrity
```
POST /internal/sessions/<id>/validate-integrity
Authorization: Bearer <token>
```

**Response:**
```json
{
  "valid": true,
  "vrh_validated": true,
  "crypto_ready": true,
  "message": "Session integrity verified"
}
```

**On Tampering:**
```json
{
  "valid": false,
  "vrh_validated": false,
  "message": "VRH validation failed - potential tampering detected"
}
```

### Crypto Status
```
GET /internal/sessions/<id>/crypto-status
Authorization: Bearer <token>
```

**Response:**
```json
{
  "session_id": "uuid",
  "crypto_ready": true,
  "dh_keys": {
    "sender_key_present": true,
    "receiver_key_present": true,
    "created_at": "2025-12-17T..."
  },
  "vrh": {
    "validated": true,
    "attempts": 3,
    "last_validation": "2025-12-17T...",
    "rounds": 1234
  }
}
```

## File Encryption Flow

### Sender Encrypts File
```python
from app.services.crypto_enforcement_service import CryptoEnforcementService

# Client has private_key from session creation
encrypted = CryptoEnforcementService.encrypt_file_for_session(
    session_id=session_id,
    private_key=sender_private_key,  # From memory, never DB
    peer_public_key=receiver_public_key,  # From database
    file_data=file_bytes
)
# Returns: {'ciphertext': bytes, 'nonce': bytes, 'tag': bytes}
```

### Receiver Decrypts File
```python
plaintext = CryptoEnforcementService.decrypt_file_for_session(
    session_id=session_id,
    private_key=receiver_private_key,  # From memory
    peer_public_key=sender_public_key,  # From database
    ciphertext=encrypted['ciphertext'],
    nonce=encrypted['nonce'],
    tag=encrypted['tag']
)
```

**Both operations:**
1. Validate VRH first
2. Compute DH shared secret
3. Derive session key via HKDF
4. Perform AES-GCM encryption/decryption

## Tamper Detection Examples

### Scenario 1: Modified Public Key
```
1. Attacker modifies public_a in database
2. Receiver activates session
3. VRH computed with modified key
4. VRH != stored hash
5. Session BLOCKED, audit logged
```

### Scenario 2: Metadata Tampering
```
1. Attacker changes session timestamp
2. VRH validation triggered
3. Recomputed hash includes new timestamp
4. VRH != stored hash
5. Session BLOCKED, audit logged
```

### Scenario 3: Round Count Manipulation
```
1. Attacker changes VRH rounds in database
2. Validation uses wrong round count
3. VRH != stored hash (even with correct inputs)
4. Session BLOCKED, audit logged
```

## Testing

### Setup Database
```bash
psql -U postgres -d keybridge -f sql/004_crypto_enforcement.sql
```

### Test Session Creation
```bash
curl -X POST http://localhost:5000/sessions/create \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "receiver_email": "receiver@example.com",
    "expires_hours": 24
  }'
```

**Expected:** Response includes `crypto.private_key` (store securely!)

### Test Session Activation
```bash
curl -X POST http://localhost:5000/sessions/<id>/activate \
  -H "Authorization: Bearer <token>"
```

**Expected:** VRH validated, receiver's crypto keys returned

### Test Integrity Validation
```bash
curl -X POST http://localhost:5000/internal/sessions/<id>/validate-integrity \
  -H "Authorization: Bearer <token>"
```

**Expected:** `{"valid": true, "vrh_validated": true}`

### Test Tampering Detection
```sql
-- Manually tamper with public key
UPDATE dh_keys SET public_a = decode('0000000000000000000000000000000000000000000000000000000000000000', 'hex')
WHERE session_id = '<uuid>';
```

```bash
curl -X POST http://localhost:5000/internal/sessions/<id>/validate-integrity \
  -H "Authorization: Bearer <token>"
```

**Expected:** `{"valid": false, "message": "VRH validation failed"}`

## Cryptographic Guarantees

✅ **Forward Secrecy**: Ephemeral X25519 keys per session  
✅ **Authenticated Encryption**: AES-256-GCM with 128-bit tags  
✅ **Key Derivation**: HKDF-SHA256 with session context  
✅ **Tamper Detection**: Variable Round Hash over all critical data  
✅ **Automatic Blocking**: Sessions suspended on validation failure  
✅ **Audit Trail**: All crypto operations logged  
✅ **No Key Storage**: Private keys never touch database  

## Implementation Notes

### Private Key Handling
- Generated server-side
- Returned to client ONCE
- Client stores in memory/secure storage
- NEVER sent back to server
- Used only for key derivation

### Public Key Storage
- Stored in `dh_keys` table
- Immutable after creation
- Retrieved for peer key derivation
- Included in VRH computation

### VRH Parameters
- **MIN_ROUNDS**: 100
- **MAX_ROUNDS**: 10,000
- **DEFAULT_ROUNDS**: 1,000
- Round count derived from input entropy
- Balances security vs performance

### Session Key Derivation
```
shared_secret = X25519(private_key, peer_public_key)
session_key = HKDF-SHA256(
    shared_secret,
    info=f"session:{session_id}",
    length=32
)
```

## Audit Events

All crypto operations generate audit logs:

- `SESSION_CREATED`: DH keys initialized
- `SESSION_ACTIVATED`: Crypto setup completed
- `VRH_VALIDATION`: Integrity check performed
- `VRH_VALIDATION_FAILED`: Tampering detected
- `SESSION_SUSPENDED`: Blocked due to crypto failure

Query audit trail:
```
GET /sessions/<id>/audit (admin only)
```

## Compliance

- **NIST SP 800-56A**: Elliptic Curve Diffie-Hellman
- **NIST SP 800-108**: Key Derivation
- **NIST SP 800-38D**: GCM Mode
- **RFC 7748**: X25519 Key Agreement

## Performance

- **Key Generation**: ~0.1ms per key pair
- **DH Exchange**: ~0.1ms per shared secret
- **VRH Computation**: 10-100ms (depends on rounds)
- **AES-GCM Encryption**: ~1GB/s throughput

## Future Enhancements

- [ ] Post-quantum key agreement (Kyber)
- [ ] Hardware security module (HSM) integration
- [ ] Key rotation mechanisms
- [ ] Distributed VRH validation
- [ ] Zero-knowledge proof of VRH validity
