# OOB (Out-of-Band) Session Implementation

## Overview

This document describes the OOB session protocol implemented in Key-Bridge that mitigates man-in-the-middle (MITM) attacks on Diffie-Hellman key exchange by using split-key cryptography across multiple trust domains.

## Security Problem

**Classical Diffie-Hellman Limitation:**
- DH key exchange securely derives a shared secret
- However, it does NOT authenticate the communicating parties
- This allows MITM attacks where an attacker:
  1. Intercepts sender's public key
  2. Generates their own DH keypair
  3. Sends fake public key to sender
  4. Sends fake public key to receiver
  5. Establishes separate keys with both parties
  6. Can decrypt, read, and re-encrypt all messages

## Our Solution: Split-Key Protocol

We accept the DH authentication limitation but mitigate it through **key fragmentation across trust domains**.

### Protocol Flow

```
┌─────────┐                    ┌─────────┐                    ┌──────────┐
│ Sender  │                    │ Server  │                    │ Receiver │
└────┬────┘                    └────┬────┘                    └────┬─────┘
     │                              │                              │
     │  1. Generate DH Keypair      │                              │
     ├─────────────────────────────>│                              │
     │                              │  2. Generate DH Keypair       │
     │                              ├──────────────────────────────>│
     │                              │                              │
     │  3. Exchange Public Keys     │                              │
     │<────────────────────────────>│<────────────────────────────>│
     │                              │                              │
     │  4. Both Derive Shared Secret (DH)                          │
     │                              │                              │
     │  5. Server Derives Session Key from Shared Secret           │
     │                         KDF(shared_secret)                  │
     │                              │                              │
     │  6. Server Splits Session Key                               │
     │                    session_key → (Fragment A, Fragment B)   │
     │                              │                              │
     │  7. Fragment A stored in DB  │                              │
     │                       (Primary Channel)                     │
     │                              │                              │
     │  8. Fragment B sent via Email                              │
     │                              ├──────────────────────────────>│
     │                         (OOB Channel)                       │
     │                              │                              │
     │  9. Receiver needs BOTH fragments to decrypt                │
     │                              │                              │
     │ 10. Reconstruction: session_key = Fragment A ⊕ Fragment B   │
     │                              │                              │
     └──────────────────────────────┴──────────────────────────────┘
```

### Key Security Properties

1. **Two Trust Domains:**
   - **Primary Channel:** Database (Fragment A)
   - **OOB Channel:** Email (Fragment B)
   
2. **MITM Limitation:**
   - Even if attacker performs perfect MITM on DH exchange
   - Attacker only gets one fragment (from primary channel)
   - Cannot intercept email (different trust domain)
   - Single fragment is cryptographically useless (random data)

3. **Email Compromise Limitation:**
   - If attacker compromises email only
   - Gets Fragment B but not Fragment A
   - Cannot decrypt files

4. **Database Compromise Limitation:**
   - If attacker compromises database only
   - Gets Fragment A but not Fragment B
   - Cannot decrypt files

5. **Time-Based Security:**
   - Fragments expire after 1 hour
   - Single-use semantics (fragments revoked after use)
   - Reduces attack window significantly

## Implementation Details

### Session Key Derivation

```python
# 1. DH Shared Secret (32 bytes)
shared_secret = DH_Exchange(sender_public, receiver_public)

# 2. Derive Session Key using HKDF
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

hkdf = HKDF(
    algorithm=hashes.SHA256(),
    length=32,  # 256-bit session key
    salt=None,
    info=b'oob-session-key-derivation'
)
session_key = hkdf.derive(shared_secret)
```

### Key Splitting (XOR-based)

```python
# 3. Generate Random Fragment A
fragment_a = secrets.token_bytes(32)  # Cryptographically random

# 4. Calculate Fragment B
fragment_b = session_key ⊕ fragment_a  # XOR operation

# Properties:
# - fragment_a: completely random (no information about session_key)
# - fragment_b: appears random (no information about session_key)
# - Neither fragment alone reveals anything
# - Both required: session_key = fragment_a ⊕ fragment_b
```

### Storage Model

**Database (Primary Channel):**
```sql
CREATE TABLE oob_key_fragments (
    id SERIAL PRIMARY KEY,
    session_id UUID NOT NULL,
    file_id UUID NOT NULL,
    
    -- Fragment A (base64-encoded)
    fragment_a TEXT NOT NULL,
    
    -- Hash of Fragment B for verification
    fragment_b_hash VARCHAR(64) NOT NULL,
    
    -- OOB delivery tracking
    oob_sent BOOLEAN DEFAULT FALSE,
    oob_sent_at TIMESTAMP,
    
    -- Single-use semantics
    oob_accessed BOOLEAN DEFAULT FALSE,
    oob_accessed_at TIMESTAMP,
    
    -- Revocation support
    revoked BOOLEAN DEFAULT FALSE,
    revoked_at TIMESTAMP,
    revocation_reason TEXT,
    
    -- Expiration
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP NOT NULL
);
```

**Email (OOB Channel):**
```
Subject: Your Secure File Access Key

Dear Recipient,

You have received a secure file via Key-Bridge.

Your access key fragment:
────────────────────────────────────────
<fragment_b_base64>
────────────────────────────────────────

This key fragment expires in 60 minutes.
Use this fragment along with your session access to decrypt the file.

Security Notice:
- This is a ONE-TIME use key fragment
- Keep this fragment secure and confidential
- Do not share this fragment with anyone
```

### Key Reconstruction

```python
# 1. Receiver provides Fragment B from email
fragment_b = base64.b64decode(fragment_b_from_email)

# 2. Server retrieves Fragment A from database
fragment_a = base64.b64decode(db.fetch_fragment_a(session_id))

# 3. Verify Fragment B hash
stored_hash = db.fetch_fragment_b_hash(session_id)
computed_hash = hashlib.sha256(fragment_b).hexdigest()
if stored_hash != computed_hash:
    raise ValueError("Invalid fragment")

# 4. Check expiration and single-use
if db.is_expired(session_id) or db.is_accessed(session_id):
    raise ValueError("Fragment expired or already used")

# 5. Reconstruct session key
session_key = fragment_a ⊕ fragment_b

# 6. Mark as accessed (single-use)
db.mark_accessed(session_id)

# 7. Return session key to receiver for file decryption
```

## API Endpoints

### 1. Create OOB Session

**Endpoint:** `POST /sessions/oob/create`

**Purpose:** Create OOB session with split-key protocol

**Request:**
```json
{
  "receiver_email": "receiver@example.com",
  "sender_email": "sender@example.com",
  "session_id": "uuid",
  "file_id": "uuid",
  "dh_shared_secret_b64": "base64-encoded-shared-secret"
}
```

**Response:**
```json
{
  "message": "OOB session created. Key fragment sent via email.",
  "fragment_id": 123,
  "expires_at": "2026-01-02T12:00:00Z"
}
```

**Process:**
1. Validate DH shared secret
2. Derive session key using HKDF
3. Split session key into fragments
4. Store Fragment A in database
5. Send Fragment B via email
6. Set 1-hour expiration

### 2. Reconstruct Session Key

**Endpoint:** `POST /sessions/oob/<session_id>/reconstruct`

**Purpose:** Reconstruct session key from both fragments

**Request:**
```json
{
  "fragment_b_b64": "base64-encoded-fragment-from-email"
}
```

**Response:**
```json
{
  "message": "Session key reconstructed successfully",
  "session_key_b64": "base64-encoded-session-key"
}
```

**Process:**
1. Retrieve Fragment A from database
2. Verify Fragment B hash
3. Check expiration (must be < 1 hour)
4. Check single-use status
5. Reconstruct: session_key = Fragment A ⊕ Fragment B
6. Mark fragments as accessed
7. Return session key

### 3. Revoke Fragments

**Endpoint:** `POST /sessions/oob/<session_id>/revoke`

**Purpose:** Revoke fragments if security concern arises

**Request:**
```json
{
  "reason": "Email compromise suspected"
}
```

**Response:**
```json
{
  "message": "Revoked 1 key fragment(s)",
  "revoked_count": 1
}
```

**Use Cases:**
- Sender suspects email was compromised
- Receiver reports not receiving email
- Security concern requires invalidation

## Comparison: OOB vs Server-Side

| Aspect | OOB Approach | Server-Side Approach |
|--------|--------------|---------------------|
| **MITM Resistance** | ✅ High - attacker needs both channels | ❌ Low - server stores full key |
| **Email Compromise** | ✅ Safe - only one fragment exposed | ⚠️ Medium - depends on implementation |
| **Database Breach** | ✅ Safe - only one fragment exposed | ❌ Critical - full keys exposed |
| **Complexity** | Higher - two-channel delivery | Lower - single channel |
| **User Experience** | Extra step (email fragment) | Seamless |
| **Attack Window** | 1 hour (fragment expiration) | Until session expires |
| **Use Case** | High-security file sharing | Convenience-focused sharing |

## Security Analysis

### Attack Scenarios

#### Scenario 1: MITM on DH Exchange
**Attack:**
1. Attacker intercepts DH public keys
2. Performs MITM, establishes separate keys

**Defense:**
- Attacker gets Fragment A from database
- Cannot intercept email (different trust domain)
- Fragment A alone is cryptographically useless
- **Attack Failed** ✅

#### Scenario 2: Email Compromise
**Attack:**
1. Attacker compromises receiver's email
2. Gets Fragment B from email

**Defense:**
- Attacker cannot access database (different trust domain)
- Fragment B alone is random data
- No information about session key revealed
- **Attack Failed** ✅

#### Scenario 3: Database Breach
**Attack:**
1. Attacker breaches database
2. Gets Fragment A

**Defense:**
- Attacker cannot access email (different channel)
- Fragment A alone is random data
- **Attack Failed** ✅

#### Scenario 4: Combined Attack (MITM + Email + Database)
**Attack:**
1. Attacker performs MITM on DH
2. Compromises email
3. Breaches database

**Defense:**
- Requires compromising THREE independent systems
- 1-hour time window (fragments expire)
- Single-use semantics (revoked after access)
- Extremely high attack complexity
- **Attack Significantly Hindered** ⚠️

### Limitations

1. **Not Zero-Knowledge:** Server can reconstruct session key if it stores both fragments (we only store Fragment A + hash of Fragment B)

2. **Trust in Server:** Server must be trusted to properly split keys and not log Fragment B before sending

3. **Email Security:** Assumes email channel is independent from primary channel

4. **Time Window:** 1-hour expiration is a tradeoff between security and usability

## Best Practices

### For Senders
1. ✅ Use OOB approach for sensitive files
2. ✅ Verify receiver's email address is correct
3. ✅ Inform receiver to check their email
4. ✅ Revoke fragments if email bounce occurs

### For Receivers
1. ✅ Check email immediately (1-hour expiration)
2. ✅ Copy Fragment B from email securely
3. ✅ Don't share Fragment B with anyone
4. ✅ Use fragments within time window

### For Administrators
1. ✅ Monitor fragment expiration and cleanup
2. ✅ Log all reconstruction attempts
3. ✅ Alert on multiple failed reconstruction attempts
4. ✅ Regularly audit OOB delivery success rates
5. ✅ Keep email server separate from application server

## Migration Path

To migrate existing sessions to OOB:

1. **Create OOB table:**
   ```powershell
   .\scripts\setup_oob_table.ps1
   ```

2. **Update frontend to support OOB:**
   - Add "approach" field to session creation
   - Handle Fragment B input from email
   - Call reconstruction endpoint before file download

3. **Test OOB flow:**
   ```python
   python scripts/test_oob_flow.py
   ```

4. **Monitor and adjust:**
   - Check email delivery rates
   - Adjust expiration times if needed
   - Monitor reconstruction success rates

## References

- **Diffie-Hellman Key Exchange:** [RFC 2631](https://tools.ietf.org/html/rfc2631)
- **HKDF:** [RFC 5869](https://tools.ietf.org/html/rfc5869)
- **XOR-based Secret Sharing:** [Shamir's Secret Sharing](https://en.wikipedia.org/wiki/Shamir%27s_Secret_Sharing)
- **Out-of-Band Authentication:** [NIST SP 800-63B](https://pages.nist.gov/800-63-3/sp800-63b.html)

## Conclusion

The OOB session protocol significantly increases the complexity of attacks on Diffie-Hellman key exchange by fragmenting the session key across multiple trust domains. While not perfect, it provides a practical balance between security and usability for secure file sharing.

**Key Takeaway:** Even if an attacker successfully performs MITM on the DH exchange, they can obtain at most one key fragment, which is insufficient for decryption.
