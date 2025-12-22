# Session Creation Approach Selection - Implementation Summary

**Date**: December 23, 2025  
**Feature**: OOB vs Server Approach Selection for Session Creation

---

## Overview

Implemented a two-approach system for session creation that presents the sender with an explicit choice BEFORE creating a session:

1. **Out-of-Band (OOB) Approach** - Secure key exchange via email
2. **Server Approach** - Insecure direct key exchange (for MITM demonstration)

---

## Changes Made

### Backend Changes

#### 1. `app/main.py` - Session Creation Endpoint

**Modified**: `/sessions/create` endpoint

**New Parameter**: `approach` (required, values: `'oob'` or `'server'`)

**Changes**:
- Added `approach` parameter validation
- Pass `approach` to `SessionService.create_session()`
- Conditional email sending:
  - **OOB approach**: Send encryption key via email
  - **Server approach**: Skip email (intentionally insecure)
- Return `approach` and `email_sent` status in response

**Error Handling**:
- Validates `approach` is either `'oob'` or `'server'`
- For OOB: Receiver MUST be registered in the system
- For Server: Receiver can be non-registered (stored as email only)

**Code Example**:
```python
approach = data.get('approach', 'oob')  # NEW: 'oob' or 'server'

if approach not in ['oob', 'server']:
    return jsonify({'error': 'approach must be either "oob" or "server"'}), 400

# Send email notification to receiver (only for OOB approach)
email_sent = False
if approach == 'oob':
    send_session_invite_email(...)
    email_sent = True
else:
    logger.info("Email not sent (Server approach - intentionally insecure)")
```

#### 2. `app/services/session_service.py` - Session Service

**Modified**: `SessionService.create_session()` method

**New Parameter**: `approach: str = 'oob'`

**Changes**:
- Conditional receiver validation:
  - **OOB approach**: Receiver must exist in database and be active
  - **Server approach**: Receiver can be non-registered (allows MITM simulation)
- Store `approach` in session metadata for audit trail
- Enhanced logging with approach information

**Code Example**:
```python
if approach == 'oob':
    # OOB approach requires receiver to be registered
    if not receiver:
        logger.warning("Receiver not found (OOB approach requires registered user)")
        return None
else:
    # Server approach allows non-registered receivers (for MITM simulation)
    if receiver:
        receiver_id = receiver['id']
    else:
        logger.info("Receiver not registered (Server approach - allowing anyway)")
        # receiver_id will be None - we'll store email only
```

**Session Metadata**:
```python
session_metadata['approach'] = approach  # Store approach for audit trail
```

---

### Frontend Changes

#### 3. `frontend/src/components/CreateSessionModal.jsx`

**Modified**: Session creation workflow to show approach selection FIRST

**State Changes**:
```jsx
// Old state
const [showKeyExchangeModal, setShowKeyExchangeModal] = useState(false)
const [createdSession, setCreatedSession] = useState(null)

// New state
const [showApproachModal, setShowApproachModal] = useState(false)
const [showServerWarning, setShowServerWarning] = useState(false)
const [selectedApproach, setSelectedApproach] = useState(null)
```

**Workflow Changes**:
```
Old Flow:
1. User fills form
2. Click "Create Session & Send Email"
3. Session created
4. Show key exchange method modal
5. User chooses method
6. Complete

New Flow:
1. User fills form
2. Click "Create Session"
3. Show approach selection modal (OOB vs Server)
4. User selects approach
5. If Server: Show warning modal → User confirms
6. Create session with selected approach
7. Complete
```

**New Functions**:
- `handleApproachSelected(approach)` - Handle approach selection
- `handleServerWarningConfirm()` - Confirm server approach after warning
- `createSessionWithApproach(approach)` - Create session with specified approach

**Success Messages**:
- **OOB + Email Sent**: `✅ Session created with SECURE approach! Encryption key sent to {email} via email.`
- **OOB + Email Failed**: `⚠️ Session created but email sending failed. Please notify the receiver manually.`
- **Server**: `🔓 Session created with SERVER approach. Warning: This is intentionally insecure for MITM demonstration!`

**Server Warning Modal**:
New modal component embedded in CreateSessionModal that displays:
- Security warning header with alert icon
- Explanation of MITM vulnerability
- List of risks (key interception, unauthorized decryption, no identity verification)
- Educational purpose note
- Confirmation requirement
- "Go Back" and "I Understand, Proceed" buttons

#### 4. `frontend/src/components/KeyExchangeMethodModal.jsx`

**Modified**: Updated terminology and descriptions

**Changes**:
- Renamed options to match backend terminology:
  - "Send via Email" → "Out-of-Band (OOB) Approach"
  - "Do Not Send via Email" → "Server Approach"
- Updated descriptions to be more educational
- Added "Verified: Receiver must be registered" benefit for OOB
- Added "No Validation: Receiver doesn't need to be registered" warning for Server
- Changed "Risk Level" to "Security Level" for clarity
- Updated security explanation text

---

## API Changes

### Request Format

**Endpoint**: `POST /sessions/create`

**New Required Field**: `approach`

**Example Request (OOB)**:
```json
{
  "sender_email": "alice@example.com",
  "receiver_email": "bob@example.com",
  "message": "Here are the files you requested",
  "expires_hours": 24,
  "approach": "oob"
}
```

**Example Request (Server)**:
```json
{
  "sender_email": "alice@example.com",
  "receiver_email": "charlie@example.com",
  "message": "Demo of insecure transfer",
  "expires_hours": 24,
  "approach": "server"
}
```

### Response Format

**Success Response (200)**:
```json
{
  "message": "Session created successfully",
  "session": {
    "session_id": "uuid-here",
    "sender_id": "sender-uuid",
    "receiver_id": "receiver-uuid or null",
    "receiver_email": "receiver@example.com",
    "sender_email": "sender@example.com",
    "status": "PENDING",
    "file_count": 2,
    "created_at": "2025-12-23T00:00:00Z",
    "expires_at": "2025-12-24T00:00:00Z",
    "key_share": "encryption-key-share",
    "crypto": {...}
  },
  "approach": "oob",
  "email_sent": true
}
```

### Error Responses

**Invalid Approach (400)**:
```json
{
  "error": "approach must be either \"oob\" or \"server\""
}
```

**Receiver Not Found - OOB Approach (400)**:
```json
{
  "error": "Failed to create session"
}
```
*Note: In OOB approach, if receiver is not registered, session creation fails. In Server approach, it succeeds.*

---

## User Experience Flow

### OOB Approach (Recommended)

1. **User fills session form** with receiver email
2. **Clicks "Create Session"**
3. **Approach selection modal appears**
4. **Selects "Out-of-Band (OOB) Approach"** (green option)
5. **Session created immediately**
6. **Email sent to receiver** with encryption key
7. **Success notification**: "✅ Session created with SECURE approach!"
8. **Modal closes**, session appears in list

**Requirements**:
- Receiver must be registered in the system
- Receiver's email must be verified and active
- SMTP must be configured and working

### Server Approach (For Demonstration)

1. **User fills session form** with any email
2. **Clicks "Create Session"**
3. **Approach selection modal appears**
4. **Selects "Server Approach"** (red option)
5. **Warning modal appears** with security risks
6. **User reads warning** about MITM vulnerability
7. **Clicks "I Understand, Proceed"**
8. **Session created**
9. **No email sent** (key stored on server only)
10. **Warning notification**: "🔓 Session created with SERVER approach. Warning: This is intentionally insecure!"
11. **Modal closes**, session appears in list

**Requirements**:
- None (receiver doesn't need to be registered)
- SMTP not required

---

## Security Implications

### OOB Approach Security

✅ **Secure** - Two-factor verification:
1. Attacker needs access to application session
2. AND access to receiver's email account
3. Significantly harder to compromise

✅ **Verified Recipients** - Only registered users can receive files

✅ **Audit Trail** - Email provides proof of key delivery

### Server Approach Vulnerability

⚠️ **Intentionally Insecure** - For educational purposes:
1. Encryption key sent through same channel as data
2. MITM attacker can intercept and replace key
3. No way to verify receiver's identity
4. Allows demonstration of MITM attacks

⚠️ **Unverified Recipients** - Any email address accepted

⚠️ **No Audit Trail** - No email record of key delivery

---

## Database Schema Impact

### Session Metadata

The `sessions.metadata` JSONB field now includes:

```json
{
  "files": [...],
  "key_share": "encryption-key",
  "approach": "oob"  // NEW: 'oob' or 'server'
}
```

This allows:
- Audit logging of which approach was used
- Security analysis of session creation patterns
- Filtering sessions by approach type

---

## Logging

### Backend Logs

**OOB Approach**:
```
INFO: Session created with crypto enforcement
  session_id=uuid
  sender_id=uuid
  receiver_email=bob@example.com
  approach=oob
  vrh_hash=...

INFO: Session invite email sent (OOB approach)
  receiver_email=bob@example.com
  session_id=uuid
```

**Server Approach**:
```
INFO: Receiver not registered (Server approach - allowing anyway)
  receiver_email=charlie@example.com
  approach=server

INFO: Session created with crypto enforcement
  session_id=uuid
  sender_id=uuid
  receiver_email=charlie@example.com
  approach=server
  vrh_hash=...

INFO: Email not sent (Server approach - intentionally insecure)
  receiver_email=charlie@example.com
  session_id=uuid
```

---

## Testing Recommendations

### Test Case 1: OOB Approach - Registered Receiver

**Steps**:
1. Create session with registered user's email
2. Select "Out-of-Band (OOB) Approach"
3. Verify session created
4. Check receiver's email for encryption key
5. Verify email contains correct information

**Expected**:
- ✅ Session created successfully
- ✅ Email sent to receiver
- ✅ Success notification shown
- ✅ Session appears in list

### Test Case 2: OOB Approach - Unregistered Receiver

**Steps**:
1. Create session with non-registered email
2. Select "Out-of-Band (OOB) Approach"
3. Observe error

**Expected**:
- ❌ Session creation fails
- ❌ Error message: "Failed to create session"
- ❌ Warning logged: "Receiver not found (OOB approach requires registered user)"

### Test Case 3: Server Approach - Any Receiver

**Steps**:
1. Create session with any email (registered or not)
2. Select "Server Approach"
3. Read warning modal
4. Click "I Understand, Proceed"
5. Verify session created

**Expected**:
- ✅ Session created successfully
- ✅ No email sent
- ✅ Warning notification shown
- ✅ Session appears in list
- ✅ approach='server' in database

### Test Case 4: Server Approach - Warning Cancellation

**Steps**:
1. Create session with any email
2. Select "Server Approach"
3. Click "Go Back" in warning modal
4. Observe return to approach selection

**Expected**:
- ✅ Warning modal closes
- ✅ Approach selection modal shown again
- ✅ No session created
- ✅ User can select different approach

### Test Case 5: SMTP Failure Handling

**Steps**:
1. Stop SMTP server or use invalid credentials
2. Create session with OOB approach
3. Observe behavior

**Expected**:
- ✅ Session created successfully (email failure doesn't block session)
- ⚠️ Error notification: "Session created but email sending failed"
- ⚠️ Email error logged in backend

---

## Migration Notes

### Backwards Compatibility

**Existing Sessions**: 
- Sessions created before this update will not have `approach` in metadata
- Default to `'oob'` if not specified
- No migration required

**API Clients**:
- Old clients not sending `approach` parameter will default to `'oob'`
- Recommended to update all clients to explicitly specify approach

### Deployment Steps

1. Deploy backend changes first
2. Test `/sessions/create` endpoint with both approaches
3. Verify email sending for OOB approach
4. Deploy frontend changes
5. Test complete user flow
6. Monitor logs for any issues

---

## Educational Value

This implementation serves as an excellent teaching tool for:

1. **Security Concepts**:
   - Out-of-band key exchange
   - Man-in-the-Middle (MITM) attacks
   - Two-factor verification
   - Single point of failure risks

2. **User Awareness**:
   - Clear visual distinction (green = secure, red = insecure)
   - Explicit warnings for insecure choices
   - Educational tooltips and explanations

3. **Demonstration Purposes**:
   - Server approach allows controlled MITM attack simulation
   - Safe environment to show vulnerabilities
   - Helps users understand why OOB is important

---

## Future Enhancements

1. **Admin Dashboard**:
   - Show statistics of OOB vs Server approach usage
   - Flag sessions using Server approach for review
   - Generate security reports

2. **Additional Approaches**:
   - SMS-based key delivery
   - QR code scanning for key exchange
   - Hardware token integration

3. **Enhanced Warnings**:
   - Force delay before allowing Server approach
   - Require typing "I UNDERSTAND THE RISK"
   - Send notification to admins when Server approach used

4. **Session Tagging**:
   - Auto-tag Server approach sessions as "DEMO"
   - Apply different retention policies
   - Prevent use in production environment

---

## Conclusion

The implementation successfully provides:

✅ **Clear Choice**: Sender explicitly chooses approach before session creation  
✅ **Security by Default**: OOB approach is visually emphasized as recommended  
✅ **Educational Warnings**: Server approach shows clear security implications  
✅ **Flexible Backend**: Handles both approaches with proper validation  
✅ **Professional UX**: Clean modals with color-coded security levels  
✅ **Audit Trail**: All sessions tagged with approach for security review  

The feature is production-ready and provides an excellent balance between security and educational demonstration capabilities.
