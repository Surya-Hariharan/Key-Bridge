# File Encryption Implementation Guide

## Overview

Key-Bridge implements **end-to-end encryption** for ALL file types using industry-standard **AES-256-GCM** (Advanced Encryption Standard with Galois/Counter Mode).

### ✅ Encrypted File Types

The system encrypts ALL file types, including but not limited to:

#### Documents
- **PDF** (.pdf) - Portable Document Format
- **Word** (.doc, .docx) - Microsoft Word documents
- **OpenDocument** (.odt) - OpenDocument Text

#### Spreadsheets
- **Excel** (.xls, .xlsx) - Microsoft Excel spreadsheets
- **CSV** (.csv) - Comma-Separated Values
- **OpenDocument Spreadsheet** (.ods)

#### Notebooks
- **Jupyter Notebooks** (.ipynb) - Interactive Python notebooks

#### Text Files
- **Plain Text** (.txt)
- **Markdown** (.md)
- **JSON** (.json)
- **XML** (.xml)

#### Archives
- **ZIP** (.zip)
- **TAR** (.tar, .tar.gz)
- **7-Zip** (.7z)

#### Images, Code, and Others
- All other file types are encrypted as binary data

---

## Encryption Architecture

### 1. Encryption Algorithm: AES-256-GCM

**Why AES-256-GCM?**
- **AES-256**: Industry-standard symmetric encryption with 256-bit keys
- **GCM Mode**: Provides both confidentiality (encryption) and authenticity (integrity verification)
- **NIST Approved**: Recommended by NIST for authenticated encryption
- **Performance**: Hardware-accelerated on modern processors

### 2. Encryption Flow

#### A. Session Creation with Files (Temporary Key Method)

When files are uploaded during session creation:

```
1. User uploads files → Frontend (FormData)
2. Backend receives files → session_service.py
3. Generate 256-bit AES key → os.urandom(32)
4. For each file:
   a. Validate file type and content
   b. Detect accurate MIME type
   c. Generate 96-bit nonce (unique per file)
   d. Encrypt: ciphertext = AES-256-GCM(key, nonce, plaintext)
   e. Extract authentication tag (last 16 bytes)
   f. Calculate SHA-256 hash of original file
   g. Save encrypted file to disk (.enc extension)
   h. Store metadata in encrypted_files table
5. Store encryption key in session metadata (secure storage)
6. NEVER store plaintext files
```

**Database Storage:**
```sql
INSERT INTO encrypted_files (
    id,                    -- UUID
    session_id,           -- Session reference
    file_path,            -- Path to encrypted file
    original_filename,    -- Original name (for download)
    file_size_bytes,      -- Original size
    encrypted_size_bytes, -- Encrypted size
    nonce,                -- 96-bit GCM nonce
    tag,                  -- 128-bit authentication tag
    uploaded_by,          -- User ID
    content_type,         -- Detected MIME type
    checksum_sha256,      -- Hash of original content
    max_downloads         -- Download limit
)
```

#### B. Post-Session Upload (DH Key Exchange Method)

When files are uploaded after receiver joins:

```
1. Sender generates DH keypair → initialize_session_crypto()
2. Receiver generates DH keypair → activate_receiver_crypto()
3. Both derive shared secret → DH(private_a, public_b)
4. Derive AES-256 key from shared secret → KDF
5. Encrypt file with derived key → AES-256-GCM
6. Split key into server/client halves
7. Server half: encrypted and stored in DB
8. Client half: sent via email (OOB delivery)
9. Store encrypted file + metadata
```

### 3. Decryption Flow

```
1. User requests file download
2. Backend verifies access permissions
3. Retrieve encryption key:
   - Temporary key: from session metadata
   - DH-based: reassemble from server + client halves
4. Read encrypted file from disk
5. Decrypt: plaintext = AES-256-GCM-decrypt(key, nonce, ciphertext, tag)
6. Verify authentication tag (prevents tampering)
7. Verify SHA-256 hash (integrity check)
8. Send plaintext to user
9. Update download counter
10. Never save plaintext to disk
```

---

## Security Features

### 1. Authenticated Encryption (AES-GCM)

**Provides:**
- **Confidentiality**: Only authorized parties can decrypt
- **Integrity**: Detects any tampering with ciphertext
- **Authenticity**: Verifies data comes from expected source

**Technical Details:**
- 256-bit encryption key
- 96-bit nonce (unique per encryption operation)
- 128-bit authentication tag
- Associated Data (AD): None (binary file encryption)

### 2. Key Management

#### Temporary Key Approach
- 256-bit random key generated with `os.urandom(32)`
- Cryptographically secure random number generator
- Key stored in session metadata (JSON field)
- **Note**: For production, use dedicated key management service (KMS)

#### DH-Based Approach
- Diffie-Hellman key exchange for end-to-end security
- Server half: encrypted with server-side key
- Client half: delivered out-of-band (email)
- Key reassembly requires both halves

### 3. Integrity Verification

**Multiple layers:**
1. **SHA-256 Hash**: Computed on original file, stored in DB
2. **GCM Authentication Tag**: 128-bit tag verifies ciphertext integrity
3. **Database Constraints**: Validate hash format, nonce/tag lengths

### 4. File Type Validation

```python
# Validate before encryption
is_valid, msg = FileTypeValidator.validate_file_content(filename, data)

# PDF validation
if filename.endswith('.pdf'):
    assert data.startswith(b'%PDF')

# ZIP-based formats (Excel, Word, etc.)
if filename.endswith(('.xlsx', '.docx')):
    assert data.startswith(b'PK')

# Jupyter notebooks
if filename.endswith('.ipynb'):
    json.loads(data.decode('utf-8'))
```

---

## Code Implementation

### Key Files

1. **`app/utils/file_type_validator.py`**
   - File type detection and validation
   - Content-type mapping
   - Magic number verification

2. **`app/services/session_service.py`**
   - Session creation with file encryption
   - Temporary key generation
   - Batch file processing

3. **`app/services/file_encryption_service.py`**
   - DH-based encryption
   - File upload/download
   - Key splitting and reassembly

4. **`app/main.py`**
   - Upload/download endpoints
   - Access control
   - Audit logging

### Example: Encrypting a File

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os

# Generate encryption key (256-bit)
key = os.urandom(32)

# Create AES-GCM cipher
aesgcm = AESGCM(key)

# Generate unique nonce for this file (96-bit)
nonce = os.urandom(12)

# Read file content
with open('document.pdf', 'rb') as f:
    plaintext = f.read()

# Encrypt (includes authentication tag)
ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext, None)

# Split ciphertext and tag
tag = ciphertext_with_tag[-16:]  # Last 16 bytes
ciphertext = ciphertext_with_tag[:-16]

# Save encrypted file
with open('document.pdf.enc', 'wb') as f:
    f.write(ciphertext)

# Store nonce, tag, and key securely in database
```

### Example: Decrypting a File

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Retrieve from database
key = bytes.fromhex(stored_key_hex)
nonce = stored_nonce_bytes
tag = stored_tag_bytes

# Read encrypted file
with open('document.pdf.enc', 'rb') as f:
    ciphertext = f.read()

# Create AES-GCM cipher
aesgcm = AESGCM(key)

# Recombine ciphertext and tag
ciphertext_with_tag = ciphertext + tag

# Decrypt and verify
plaintext = aesgcm.decrypt(nonce, ciphertext_with_tag, None)

# If decryption succeeds, file is authentic and untampered
# If it fails, raises InvalidTag exception
```

---

## Database Schema

### encrypted_files Table

```sql
CREATE TABLE encrypted_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_size_bytes BIGINT NOT NULL CHECK (file_size_bytes > 0),
    encrypted_size_bytes BIGINT NOT NULL CHECK (encrypted_size_bytes > 0),
    content_type VARCHAR(255),
    nonce BYTEA NOT NULL CHECK (length(nonce) = 12),  -- 96-bit GCM nonce
    tag BYTEA NOT NULL CHECK (length(tag) = 16),      -- 128-bit auth tag
    checksum_sha256 CHAR(64) NOT NULL CHECK (checksum_sha256 ~ '^[a-f0-9]{64}$'),
    uploaded_by UUID NOT NULL REFERENCES users(id),
    uploaded_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    max_downloads INTEGER NOT NULL DEFAULT -1,
    download_count INTEGER NOT NULL DEFAULT 0,
    last_downloaded_at TIMESTAMP WITH TIME ZONE,
    last_downloaded_by UUID REFERENCES users(id),
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT download_count_valid CHECK (download_count >= 0),
    CONSTRAINT download_limit CHECK (
        max_downloads = -1 OR download_count <= max_downloads
    )
);

CREATE INDEX idx_encrypted_files_session_id ON encrypted_files(session_id);
CREATE INDEX idx_encrypted_files_uploaded_by ON encrypted_files(uploaded_by);
```

---

## Security Best Practices

### ✅ Implemented

1. **Strong Encryption**: AES-256-GCM with 256-bit keys
2. **Unique Nonces**: Fresh nonce for every encryption operation
3. **Authenticated Encryption**: GCM mode prevents tampering
4. **Integrity Verification**: SHA-256 hash + GCM tag
5. **No Plaintext Storage**: Files only exist encrypted on disk
6. **Secure Random**: Cryptographically secure `os.urandom()`
7. **File Type Validation**: Prevent malicious file uploads
8. **Access Control**: Authorization checks before decryption
9. **Audit Logging**: Track all file operations

### 🔒 Production Recommendations

1. **Key Management Service (KMS)**
   - Use AWS KMS, Azure Key Vault, or HashiCorp Vault
   - Don't store keys in database metadata
   - Implement key rotation

2. **Hardware Security Modules (HSM)**
   - Store master encryption keys in HSM
   - FIPS 140-2 Level 2+ compliance

3. **Rate Limiting**
   - Limit encryption/decryption operations per user
   - Prevent brute-force attacks

4. **Monitoring**
   - Alert on unusual encryption patterns
   - Monitor failed decryption attempts
   - Track key access

5. **Compliance**
   - GDPR: Right to deletion (implement secure deletion)
   - HIPAA: Audit trails + access controls
   - PCI-DSS: Encryption at rest + in transit

---

## Testing Encryption

### Manual Test

1. **Upload a file**:
   ```bash
   curl -X POST http://localhost:5000/sessions/create \
     -F "sender_email=sender@test.com" \
     -F "receiver_email=receiver@test.com" \
     -F "files=@test.pdf" \
     -F "approach=server"
   ```

2. **Verify encryption on disk**:
   ```bash
   # Original file
   file test.pdf
   # Output: PDF document, version 1.4
   
   # Encrypted file
   file data/encrypted_messages/*.enc
   # Output: data (binary, no recognizable format)
   ```

3. **Verify in database**:
   ```sql
   SELECT 
       original_filename,
       content_type,
       file_size_bytes,
       encrypted_size_bytes,
       length(nonce) as nonce_len,
       length(tag) as tag_len
   FROM encrypted_files;
   ```

4. **Download and verify**:
   - Download file through frontend
   - Verify it matches original (SHA-256 hash)

---

## Conclusion

Key-Bridge implements **industry-standard end-to-end encryption** for ALL file types:

- ✅ **AES-256-GCM**: Authenticated encryption
- ✅ **All File Types**: PDF, Excel, CSV, IPYNB, Word, TXT, etc.
- ✅ **No Plaintext**: Files never stored unencrypted
- ✅ **Integrity Verified**: SHA-256 + GCM authentication
- ✅ **Access Controlled**: Authorization + audit logging

**Files are encrypted from upload to download, ensuring complete data protection.**
