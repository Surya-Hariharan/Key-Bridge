# Quick Reference: Two Approaches

## 🔴 SERVER APPROACH (Insecure - Demo Only)

### Receiver Dashboard View:
```
┌─────────────────────────────────────────────┐
│ Session: abc123... [PENDING] [⚠️ Server]    │
├─────────────────────────────────────────────┤
│ Join Session Details                        │
│                                             │
│ Session ID:                                 │
│ ┌─────────────────────┐ [📋 Copy]          │
│ │ abc123...           │                     │
│ └─────────────────────┘                     │
│                                             │
│ Shared Secret Key: [👁 Show Key]            │
│ ┌─────────────────────┐ [📋 Copy]          │
│ │ nFQR3vE... (shown)  │                     │
│ └─────────────────────┘                     │
│ ⚠️ Server approach - less secure           │
│                                             │
│ 📋 Quick Join:                              │
│ 1. Click "Show Key" above                   │
│ 2. Click "Join Session" button              │
│                                             │
│           [🔑 Join Session]                 │
└─────────────────────────────────────────────┘
```

### Flow:
1. **Sender:** Create session → Select "Server"
2. **Backend:** Store key on server
3. **Receiver:** Login → See session
4. **Receiver:** Click "Show Key" → Key appears
5. **Receiver:** Click "Join Session" → Joins instantly
6. **Status:** PENDING → ACTIVE

### Key Features:
- ⚡ **Fast** - No email needed
- 👁 **Key visible** in dashboard
- ⚠️ **Insecure** - MITM vulnerable
- 🎯 **Use case:** Demo, non-sensitive data

---

## 🟢 OOB APPROACH (Secure - Production)

### Receiver Dashboard View:
```
┌─────────────────────────────────────────────┐
│ Session: abc123... [PENDING] [🔒 OOB]       │
├─────────────────────────────────────────────┤
│ Join Session Details                        │
│                                             │
│ Session ID:                                 │
│ ┌─────────────────────┐ [📋 Copy]          │
│ │ abc123...           │                     │
│ └─────────────────────┘                     │
│                                             │
│ ┌─ Shared Secret Sent via Email ─────────┐ │
│ │ 🔒 This session uses the secure OOB     │ │
│ │                                          │ │
│ │ ✉️ Check your email for the key        │ │
│ │    (receiver@example.com)               │ │
│ │                                          │ │
│ │ 💡 Tip: Search "Key-Bridge" in inbox   │ │
│ └──────────────────────────────────────────┘ │
│                                             │
│ 📋 Quick Join:                              │
│ 1. Check email for key                      │
│ 2. Click "Join Session" below               │
│                                             │
│           [🔑 Join Session]                 │
└─────────────────────────────────────────────┘
```

### Receiver Email:
```
Subject: 🔐 Secure Files from sender@example.com

You've received files from sender@example.com

Session ID: abc123-def456-ghi789
Access Key: nFQR3vEXg8hN2kM...

Message: Here are the files you requested

Expires: Dec 24, 2025 at 10:30 AM

Visit https://keybridge.local/sessions/join
```

### Flow:
1. **Sender:** Create session → Select "OOB"
2. **Backend:** Send email with key
3. **Receiver:** Check email → Copy key
4. **Receiver:** Login → See session
5. **Receiver:** Click "Join Session" → Enter key
6. **Status:** PENDING → ACTIVE

### Key Features:
- 🔒 **Secure** - Key via email (separate channel)
- ❌ **Key NOT shown** in dashboard
- ✉️ **Email required**
- 🎯 **Use case:** Production, sensitive data

---

## Comparison

| | SERVER | OOB |
|---|---|---|
| **Speed** | ⚡ Instant | 🐌 Requires email |
| **Security** | ⚠️ Low | 🔒 High |
| **Key Visibility** | 👁 Dashboard | ✉️ Email only |
| **MITM Risk** | ❌ Vulnerable | ✅ Protected |
| **Use Case** | Demo | Production |

---

## API Quick Reference

### Create Session
```http
POST /sessions
{
  "receiver_email": "user@example.com",
  "sender_email": "sender@example.com",
  "approach": "server",  // or "oob"
  "expires_hours": 24
}
```

### Get Key (SERVER only)
```http
GET /sessions/{session_id}/key-share
Authorization: Bearer {token}
```

### Join Session
```http
POST /sessions/join
{
  "session_id": "abc123...",
  "key_share": "nFQR3vE..."
}
```

---

## Testing Commands

### SERVER Approach Test:
```bash
# 1. Create
curl -X POST http://localhost:5000/sessions \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"receiver_email":"test@example.com","approach":"server"}'

# 2. Get Key
curl http://localhost:5000/sessions/$SESSION_ID/key-share \
  -H "Authorization: Bearer $RECEIVER_TOKEN"

# 3. Join
curl -X POST http://localhost:5000/sessions/join \
  -H "Authorization: Bearer $RECEIVER_TOKEN" \
  -d '{"session_id":"$SESSION_ID","key_share":"$KEY"}'
```

### OOB Approach Test:
```bash
# 1. Create (email sent automatically)
curl -X POST http://localhost:5000/sessions \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"receiver_email":"test@example.com","approach":"oob"}'

# 2. Check email for key

# 3. Join
curl -X POST http://localhost:5000/sessions/join \
  -H "Authorization: Bearer $RECEIVER_TOKEN" \
  -d '{"session_id":"$SESSION_ID","key_share":"$KEY_FROM_EMAIL"}'
```

---

## Status Flow

```
PENDING → (Join) → ACTIVE → (Download) → COMPLETED
   ↓
EXPIRED (if timeout)
```

---

**Remember:**
- 🔴 SERVER = Fast but insecure (demo only)
- 🟢 OOB = Slower but secure (production ready)
