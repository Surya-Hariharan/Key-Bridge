# Two Approaches Workflow - Complete Guide

## Overview

Key-Bridge supports two different approaches for sharing files and encryption keys:

1. **SERVER APPROACH** - Key transmitted via server (faster but less secure - MITM vulnerable)
2. **OOB APPROACH** - Key sent Out-of-Band via email (slower but more secure)

---

## 🔴 SERVER APPROACH Workflow

### Sender Perspective:

1. **Create Session**
   - Go to "Create Session" page
   - Enter receiver email
   - Select **"Server Approach"**
   - Upload file(s)
   - Click "Create Session"

2. **What Happens**
   - Backend generates a `key_share` (second half of encryption key)
   - Key is stored in session metadata on the server
   - Session is created with status = `PENDING`
   - Receiver gets notification (no email sent for server approach)

3. **Sender Dashboard**
   - Session appears in "My Sessions"
   - Status shows as `PENDING` until receiver joins
   - Sender can delete or manage session

### Receiver Perspective:

1. **View Pending Sessions**
   - Login to Key-Bridge dashboard
   - Navigate to "My Sessions" or "Sessions" page
   - See sessions with status `PENDING`
   - Session card shows **SERVER APPROACH** badge (⚠️ Server)

2. **Session Card Display**
   ```
   ┌─────────────────────────────────────────┐
   │ Session: 560c1f7f-18eb-4a3f...          │
   │ Status: PENDING  ⚠️ Server              │
   │                                          │
   │ ┌─ Join Session Details ────────────┐   │
   │ │                                    │   │
   │ │ Session ID                        │   │
   │ │ ┌────────────────────┐  [Copy]   │   │
   │ │ │ 560c1f7f-18eb-...  │            │   │
   │ │ └────────────────────┘            │   │
   │ │                                    │   │
   │ │ Shared Secret Key    [Show Key]  │   │
   │ │ ┌────────────────────┐  [Copy]   │   │
   │ │ │ nFQR3vE...        │            │   │
   │ │ └────────────────────┘            │   │
   │ │                                    │   │
   │ │ ⚠️ Server approach - less secure  │   │
   │ │                                    │   │
   │ │ 📋 Quick Join:                    │   │
   │ │ 1. Click "Show Key" above         │   │
   │ │ 2. Click "Join Session" button    │   │
   │ └────────────────────────────────────┘   │
   │                                          │
   │              [Join Session]              │
   └─────────────────────────────────────────┘
   ```

3. **Join Session**
   - **Option A: Direct Join (Recommended)**
     1. Click "Show Key" button
     2. Key appears in copyable box
     3. Click "Join Session" button
     4. Session automatically joins (key already retrieved)
   
   - **Option B: Manual Entry**
     1. Click "Join Session" button
     2. Enter the shared secret key manually
     3. Session joins

4. **After Joining**
   - Session status changes to `ACTIVE`
   - Receiver can download files
   - Encryption/decryption happens automatically

### Security Warning:
⚠️ **SERVER APPROACH IS INTENTIONALLY INSECURE** for MITM demonstration purposes.
- Server has access to the encryption key
- Server admin can intercept and decrypt files
- Vulnerable to man-in-the-middle attacks
- Use only for demonstration or non-sensitive data

---

## 🟢 OOB APPROACH Workflow (Out-of-Band)

### Sender Perspective:

1. **Create Session**
   - Go to "Create Session" page
   - Enter receiver email
   - Select **"OOB Approach"** (or leave default)
   - Upload file(s)
   - Click "Create Session"

2. **What Happens**
   - Backend generates a `key_share` (second half of encryption key)
   - Key is stored in session metadata on the server
   - Session is created with status = `PENDING`
   - **Email sent to receiver** with session details and key

3. **Email Contains:**
   - Session ID
   - Shared Secret Key (access key)
   - Sender's email
   - Message from sender (if provided)
   - Expiration time
   - Instructions to join

### Receiver Perspective:

1. **Check Email**
   - Receiver gets email: "🔐 Secure Files from [sender] - Key-Bridge"
   - Email contains:
     ```
     Session ID: 560c1f7f-18eb-4a3f-a7ac-8106a949aa7e
     Access Key: nFQR3vEXg8hN2kM...
     
     Message: Here are the files you requested
     
     Expires: Dec 24, 2025 at 10:30 AM
     ```

2. **View Pending Sessions**
   - Login to Key-Bridge dashboard
   - Navigate to "My Sessions"
   - See sessions with status `PENDING`
   - Session card shows **OOB APPROACH** badge (🔒 OOB)

3. **Session Card Display**
   ```
   ┌─────────────────────────────────────────┐
   │ Session: 560c1f7f-18eb-4a3f...          │
   │ Status: PENDING  🔒 OOB                 │
   │                                          │
   │ ┌─ Join Session Details ────────────┐   │
   │ │                                    │   │
   │ │ Session ID                        │   │
   │ │ ┌────────────────────┐  [Copy]   │   │
   │ │ │ 560c1f7f-18eb-...  │            │   │
   │ │ └────────────────────┘            │   │
   │ │                                    │   │
   │ │ ┌─ Shared Secret Sent via Email ─┐│   │
   │ │ │ 🔒 This session uses the secure││   │
   │ │ │    Out-of-Band (OOB) approach  ││   │
   │ │ │                                 ││   │
   │ │ │ ✉️ Check your email            ││   │
   │ │ │    (receiver@example.com)      ││   │
   │ │ │    for the shared secret key.  ││   │
   │ │ │                                 ││   │
   │ │ │ 💡 Tip: Search for "Key-Bridge"││   │
   │ │ │     or "Secure Files" in inbox ││   │
   │ │ └─────────────────────────────────┘│   │
   │ │                                    │   │
   │ │ 📋 Quick Join:                    │   │
   │ │ 1. Check email for key            │   │
   │ │ 2. Click "Join Session" below     │   │
   │ └────────────────────────────────────┘   │
   │                                          │
   │              [Join Session]              │
   └─────────────────────────────────────────┘
   ```

4. **Join Session**
   - Click "Join Session" button
   - Popup/prompt asks for shared secret key
   - Enter key from email
   - Click "Join" or submit

5. **After Joining**
   - Session status changes to `ACTIVE`
   - Receiver can download files
   - Encryption/decryption happens automatically

### Security Advantage:
✅ **OOB APPROACH IS MORE SECURE**
- Key transmitted via separate channel (email)
- Server cannot intercept the key during transmission
- Provides two-factor authentication (login + email access)
- Better protection against MITM attacks
- Recommended for sensitive data

---

## Comparison Table

| Feature | SERVER APPROACH | OOB APPROACH |
|---------|----------------|---------------|
| **Key Transmission** | Via server API | Via email |
| **Receiver Sees Key in Dashboard** | ✅ Yes (after "Show Key") | ❌ No (must check email) |
| **Join Speed** | ⚡ Instant | 🐌 Requires email check |
| **Security Level** | ⚠️ Low (MITM vulnerable) | 🔒 High (separate channel) |
| **Server Access to Key** | ✅ Yes | ✅ Yes (but not during transmission) |
| **Email Required** | ❌ No | ✅ Yes |
| **Recommended For** | Demo, non-sensitive | Production, sensitive data |
| **MITM Vulnerable** | ✅ Yes | ❌ No (during transmission) |

---

## Backend Implementation

### Session Creation (app/services/session_service.py)

```python
def create_session(
    sender_id: str,
    receiver_email: str,
    approach: str = 'oob',  # 'oob' or 'server'
    ...
):
    # Generate key share for receiver
    key_share = secrets.token_urlsafe(32)  # 256-bit key
    
    # Store in metadata
    session_metadata = {
        'key_share': key_share,
        'approach': approach
    }
    
    # Insert into database
    cursor.execute("""
        INSERT INTO sessions (
            session_id, sender_id, receiver_id, 
            approach, metadata, ...
        ) VALUES (%s, %s, %s, %s, %s, ...)
    """)
    
    return {
        'session_id': session_id,
        'key_share': key_share,  # Returned to sender
        'approach': approach
    }
```

### Email Sending (app/main.py)

```python
if approach == 'oob':
    # Send email with key share
    send_session_invite_email(
        receiver_email=receiver_email,
        session_id=session['session_id'],
        key_share=session.get('key_share', ''),
        ...
    )
else:
    # Server approach - no email sent
    pass
```

### Get Key Share (app/services/session_service.py)

```python
def get_session_key_share(session_id: str, user_id: str):
    # Check authorization (sender or receiver only)
    if session['sender_id'] != user_id and session['receiver_id'] != user_id:
        return None
    
    # Only for server approach
    if session['approach'] != 'server':
        return {'error': 'This session uses OOB approach. Check your email.'}
    
    # Extract key from metadata
    metadata = json.loads(session['metadata'])
    key_share = metadata.get('key_share', '')
    
    return {
        'session_id': session_id,
        'key_share': key_share,
        'approach': 'server',
        'warning': 'This key was transmitted via server (insecure - MITM vulnerable)'
    }
```

### Join Session (app/services/session_service.py)

```python
def join_session(session_id: str, receiver_id: str, key_share: str):
    # Validate session exists and not expired
    session = get_session(session_id)
    
    # Verify key share matches
    metadata = json.loads(session['metadata'])
    if metadata.get('key_share') != key_share:
        return None  # Invalid key
    
    # Update session status
    cursor.execute("""
        UPDATE sessions 
        SET status = 'ACTIVE' 
        WHERE session_id = %s
    """, (session_id,))
    
    return session
```

---

## Frontend Implementation

### SessionCard.jsx

#### For SERVER Approach Receivers:
```jsx
{isReceiver && session.status === 'PENDING' && isServerApproach && (
  <div className="join-details">
    {/* Session ID with copy button */}
    <div className="session-id">
      <input value={session.session_id} readOnly />
      <button onClick={handleCopySessionId}>Copy</button>
    </div>
    
    {/* Shared Secret with Show/Hide */}
    <div className="shared-secret">
      <button onClick={handleViewKeyShare}>Show Key</button>
      {showKeyShare && (
        <div>
          <input value={keyShare.key_share} readOnly />
          <button onClick={handleCopyKeyShare}>Copy</button>
        </div>
      )}
    </div>
    
    {/* Join Button */}
    <button onClick={handleJoinSession}>Join Session</button>
  </div>
)}
```

#### For OOB Approach Receivers:
```jsx
{isReceiver && session.status === 'PENDING' && !isServerApproach && (
  <div className="join-details">
    {/* Session ID with copy button */}
    <div className="session-id">
      <input value={session.session_id} readOnly />
      <button onClick={handleCopySessionId}>Copy</button>
    </div>
    
    {/* Email reminder - NO key shown */}
    <div className="email-reminder">
      <p>Check your email for the shared secret key</p>
      <p>Search for "Key-Bridge" in {session.receiver_email}</p>
    </div>
    
    {/* Join Button - will prompt for key */}
    <button onClick={handleJoinSession}>Join Session</button>
  </div>
)}
```

### Join Session Handler:
```javascript
const handleJoinSession = async () => {
  let keyToUse;
  
  if (isServerApproach && keyShare?.key_share) {
    // Server approach - key already retrieved
    keyToUse = keyShare.key_share;
  } else {
    // OOB approach - prompt for key
    keyToUse = prompt('Enter the Shared Secret Key from your email:');
  }
  
  if (!keyToUse) {
    toast.error('Shared secret key is required');
    return;
  }
  
  const response = await sessionAPI.joinSession({
    session_id: session.session_id,
    key_share: keyToUse
  });
  
  toast.success('Session joined successfully!');
  onUpdate();
};
```

---

## Database Schema

### sessions table:
```sql
CREATE TABLE sessions (
    session_id UUID PRIMARY KEY,
    sender_id UUID NOT NULL,
    receiver_id UUID,
    receiver_email VARCHAR(255) NOT NULL,
    sender_email VARCHAR(255),
    status VARCHAR(50) DEFAULT 'PENDING',
    approach VARCHAR(10) DEFAULT 'oob',  -- 'oob' or 'server'
    metadata JSONB,  -- Contains: { key_share, files, ... }
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    ...
);
```

### metadata JSONB structure:
```json
{
  "key_share": "nFQR3vEXg8hN2kM...",
  "approach": "server",
  "files": [
    {
      "name": "document.pdf",
      "size": 1048576,
      "uploaded": true
    }
  ]
}
```

---

## API Endpoints

### POST /sessions (Create Session)
**Request:**
```json
{
  "receiver_email": "receiver@example.com",
  "sender_email": "sender@example.com",
  "approach": "server",
  "message": "Here are the files you requested",
  "expires_hours": 24
}
```

**Response:**
```json
{
  "session_id": "560c1f7f-18eb-4a3f-a7ac-8106a949aa7e",
  "key_share": "nFQR3vEXg8hN2kM...",
  "approach": "server",
  "status": "PENDING",
  "expires_at": "2025-12-24T10:30:00Z"
}
```

### GET /sessions/<session_id>/key-share
**Only for SERVER approach**

**Response:**
```json
{
  "session_id": "560c1f7f-18eb-4a3f-a7ac-8106a949aa7e",
  "key_share": "nFQR3vEXg8hN2kM...",
  "approach": "server",
  "role": "receiver",
  "warning": "This key was transmitted via server (insecure - MITM vulnerable)",
  "mitm_demo": {
    "message": "In a real MITM attack, the server could intercept this key",
    "implications": [
      "Server has full access to decrypt files",
      "No cryptographic verification of key authenticity"
    ]
  }
}
```

### POST /sessions/join
**Request:**
```json
{
  "session_id": "560c1f7f-18eb-4a3f-a7ac-8106a949aa7e",
  "key_share": "nFQR3vEXg8hN2kM..."
}
```

**Response:**
```json
{
  "message": "Session joined successfully",
  "session": {
    "session_id": "560c1f7f-18eb-4a3f-a7ac-8106a949aa7e",
    "status": "ACTIVE",
    ...
  }
}
```

---

## Testing the Workflow

### Test SERVER Approach:
1. Login as sender (admin@keybridge.com)
2. Create session with approach="server"
3. Logout, login as receiver
4. Go to "My Sessions"
5. See PENDING session with ⚠️ Server badge
6. Click "Show Key" → Key appears
7. Click "Join Session" → Joins immediately
8. Status changes to ACTIVE
9. Download files

### Test OOB Approach:
1. Login as sender (admin@keybridge.com)
2. Create session with approach="oob"
3. Check receiver's email for key
4. Logout, login as receiver
5. Go to "My Sessions"
6. See PENDING session with 🔒 OOB badge
7. See "Check your email" message (NO key shown)
8. Click "Join Session" → Prompted for key
9. Enter key from email
10. Status changes to ACTIVE
11. Download files

---

## Troubleshooting

### "Key not showing for SERVER approach"
- Check browser console for debug logs
- Verify `session.approach === 'server'`
- Verify `isReceiver === true`
- Check if backend `/sessions/<id>/key-share` endpoint returns data

### "OOB email not received"
- Check SMTP configuration in `config/smtp.json`
- Check backend logs for email sending errors
- Verify receiver email is correct
- Check spam/junk folder

### "Join session fails"
- Verify key_share matches exactly
- Check session hasn't expired
- Ensure user is the intended receiver
- Check backend logs for validation errors

---

## Security Recommendations

1. **Production Environment:**
   - Use OOB approach for all sensitive data
   - Disable SERVER approach entirely
   - Implement additional MFA for joining sessions

2. **Development/Demo:**
   - SERVER approach is acceptable for demonstration
   - Add clear warnings about MITM vulnerability
   - Log all key access for audit trail

3. **Email Security:**
   - Use TLS for SMTP connections
   - Consider PGP encryption for email content
   - Set short expiration times for sessions

4. **Key Management:**
   - Rotate keys regularly
   - Implement key derivation functions (KDF)
   - Never log full keys in plain text

---

This workflow ensures clear separation between secure (OOB) and insecure (SERVER) approaches while providing a smooth user experience for both senders and receivers.
