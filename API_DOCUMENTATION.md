# 🚀 COMPLETE API DOCUMENTATION - Key-Bridge Backend

**Base URL:** `http://localhost:8000`  
**Authentication:** Bearer Token (JWT)  
**Password Hashing:** Argon2id (supports unlimited password length)

---

## 📋 CLEANED UP BACKEND STRUCTURE

### ✅ Active Files:
```
app/
├── main.py                          # All API endpoints
├── config.py                        # Configuration
├── models.py                        # Database models
├── database.py                      # Database connection
├── security/
│   ├── password_hasher.py          # Argon2id password hashing
│   └── token_validator.py          # JWT validation
├── services/
│   ├── auth_service.py             # Authentication service (RENAMED from auth_service_v2.py)
│   ├── session_service.py          # Session management
│   ├── agent_service.py            # AI agent service
│   ├── email_service.py            # Email sending
│   ├── crypto_service.py           # Cryptography
│   ├── signing_service.py          # Digital signatures
│   └── token_service.py            # Token generation
```

### ❌ Removed Redundant Files:
- ~~app/services/auth_service.py~~ (old bcrypt version)
- ~~app/security/hashing_tools.py~~ (old bcrypt version)
- ~~app/routes/auth_routes.py~~ (not used, endpoints in main.py)
- ~~app/routes/session_routes.py~~ (not used, endpoints in main.py)

---

## 🔐 AUTHENTICATION ENDPOINTS

### 1. Health Check
**Method:** `GET`  
**Endpoint:** `/health`  
**Authentication:** None

**Response (200):**
```json
{
  "status": "healthy",
  "timestamp": "2025-12-10T10:52:54.236000Z",
  "service": "dh-research-backend"
}
```

---

### 2. Register User
**Method:** `POST`  
**Endpoint:** `/auth/register`  
**Authentication:** None  
**Content-Type:** `application/json`

**Request Body:**
```json
{
  "first_name": "Alice",
  "last_name": "Johnson",
  "email": "alice@example.com",
  "password": "YourPasswordCanBeAnyLengthNoLimits123!@#"
}
```

**Response (201):**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "alice@example.com",
  "first_name": "Alice",
  "last_name": "Johnson",
  "message": "Registration successful. Please check your email for verification code."
}
```

**Error Responses:**
- **400 Bad Request:** Email already exists or validation error
- **500 Internal Server Error:** Server error

---

### 3. Verify Email
**Method:** `POST`  
**Endpoint:** `/auth/verify-email`  
**Authentication:** None  
**Content-Type:** `application/json`

**Request Body:**
```json
{
  "email": "alice@example.com",
  "verification_code": "123456"
}
```

**Response (200):**
```json
{
  "message": "Email verified successfully",
  "email": "alice@example.com",
  "verified": true
}
```

**Error Responses:**
- **400 Bad Request:** Invalid or expired code
- **500 Internal Server Error:** Server error

---

### 4. Login
**Method:** `POST`  
**Endpoint:** `/auth/login`  
**Authentication:** None  
**Content-Type:** `application/json`

**Request Body:**
```json
{
  "email": "alice@example.com",
  "password": "YourPasswordCanBeAnyLengthNoLimits123!@#"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Error Responses:**
- **401 Unauthorized:** Invalid email or password
- **500 Internal Server Error:** Server error

---

### 5. Get Current User
**Method:** `GET`  
**Endpoint:** `/auth/me`  
**Authentication:** Bearer Token (Required)  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200):**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "alice@example.com",
  "first_name": "Alice",
  "last_name": "Johnson",
  "last_login_at": "2025-12-10T10:52:54.236000Z"
}
```

**Error Responses:**
- **401 Unauthorized:** Invalid or expired token
- **500 Internal Server Error:** Server error

---

### 6. Refresh Token
**Method:** `POST`  
**Endpoint:** `/auth/refresh`  
**Authentication:** None  
**Content-Type:** `application/json`

**Request Body:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Error Responses:**
- **401 Unauthorized:** Invalid or expired refresh token
- **500 Internal Server Error:** Server error

---

### 7. Change Password
**Method:** `POST`  
**Endpoint:** `/auth/change-password`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "current_password": "OldPassword123!",
  "new_password": "NewPasswordCanBeAnyLengthToo456!@#"
}
```

**Response (200):**
```json
{
  "message": "Password changed successfully"
}
```

**Error Responses:**
- **400 Bad Request:** Current password incorrect or new password invalid
- **401 Unauthorized:** Invalid or expired token
- **500 Internal Server Error:** Server error

---

## 📁 SESSION MANAGEMENT ENDPOINTS

### 8. Create Session
**Method:** `POST`  
**Endpoint:** `/sessions`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "recipient_email": "bob@example.com",
  "document_name": "contract.pdf",
  "expires_hours": 24
}
```

**Response (201):**
```json
{
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "waiting_for_oob",
  "created_at": "2025-12-10T10:52:54.236000Z",
  "expires_at": "2025-12-11T10:52:54.236000Z"
}
```

---

### 9. Upload File to Session
**Method:** `POST`  
**Endpoint:** `/sessions/upload`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `multipart/form-data`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Form Data:**
- `file`: (binary file)
- `session_id`: "660e8400-e29b-41d4-a716-446655440001"

**Response (200):**
```json
{
  "message": "File uploaded successfully",
  "file_id": "770e8400-e29b-41d4-a716-446655440002",
  "session_id": "660e8400-e29b-41d4-a716-446655440001"
}
```

---

### 10. Request Session Access
**Method:** `POST`  
**Endpoint:** `/sessions/access`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "session_id": "660e8400-e29b-41d4-a716-446655440001"
}
```

**Response (200):**
```json
{
  "access_granted": true,
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "download_token": "temp_token_xyz123"
}
```

---

### 11. Download File from Session
**Method:** `GET`  
**Endpoint:** `/sessions/download`  
**Authentication:** Bearer Token (Required)  
**Query Parameters:**
- `session_id`: 660e8400-e29b-41d4-a716-446655440001

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200):**
- File download (binary stream)

---

### 12. Rekey Session
**Method:** `POST`  
**Endpoint:** `/sessions/{session_id}/rekey`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "reason": "Security policy requires key rotation"
}
```

**Response (200):**
```json
{
  "message": "Session rekeyed successfully",
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "new_key_generated": true
}
```

---

### 13. Suspend Session
**Method:** `POST`  
**Endpoint:** `/sessions/{session_id}/suspend`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "reason": "Suspicious activity detected"
}
```

**Response (200):**
```json
{
  "message": "Session suspended successfully",
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "suspended"
}
```

---

### 14. List User Sessions
**Method:** `GET`  
**Endpoint:** `/sessions`  
**Authentication:** Bearer Token (Required)  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200):**
```json
{
  "sessions": [
    {
      "session_id": "660e8400-e29b-41d4-a716-446655440001",
      "recipient_email": "bob@example.com",
      "status": "ready",
      "created_at": "2025-12-10T10:52:54.236000Z",
      "expires_at": "2025-12-11T10:52:54.236000Z"
    }
  ],
  "total": 1
}
```

---

## 🤖 AGENT (AI) ENDPOINTS

### 15. Get Agent Assessments
**Method:** `GET`  
**Endpoint:** `/agent/assessments`  
**Authentication:** Bearer Token (Required)  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200):**
```json
{
  "assessments": [
    {
      "assessment_id": "880e8400-e29b-41d4-a716-446655440003",
      "session_id": "660e8400-e29b-41d4-a716-446655440001",
      "risk_level": "low",
      "recommendations": ["Continue monitoring"],
      "timestamp": "2025-12-10T10:52:54.236000Z"
    }
  ]
}
```

---

### 16. Assess Specific Session
**Method:** `POST`  
**Endpoint:** `/agent/assess/{session_id}`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "policy": "standard"
}
```

**Response (200):**
```json
{
  "assessment_id": "880e8400-e29b-41d4-a716-446655440003",
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "risk_level": "low",
  "actions_taken": [],
  "recommendations": ["Continue monitoring"]
}
```

---

### 17. Perform Agent Action
**Method:** `POST`  
**Endpoint:** `/agent/action`  
**Authentication:** Bearer Token (Required)  
**Content-Type:** `application/json`  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "action": "REKEY_SESSION"
}
```

**Available Actions:**
- `SUSPEND_SESSION`
- `REKEY_SESSION`
- `NOTIFY_OWNER`
- `BLOCK_ACCESS`

**Response (200):**
```json
{
  "action_id": "990e8400-e29b-41d4-a716-446655440004",
  "session_id": "660e8400-e29b-41d4-a716-446655440001",
  "action": "REKEY_SESSION",
  "status": "completed",
  "timestamp": "2025-12-10T10:52:54.236000Z"
}
```

---

### 18. Get Agent Actions
**Method:** `GET`  
**Endpoint:** `/agent/actions`  
**Authentication:** Bearer Token (Required)  
**Query Parameters (Optional):**
- `session_id`: Filter by session
- `limit`: Number of results (default: 50)

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200):**
```json
{
  "actions": [
    {
      "action_id": "990e8400-e29b-41d4-a716-446655440004",
      "session_id": "660e8400-e29b-41d4-a716-446655440001",
      "action": "REKEY_SESSION",
      "status": "completed",
      "timestamp": "2025-12-10T10:52:54.236000Z"
    }
  ],
  "total": 1
}
```

---

## 👨‍💼 ADMIN ENDPOINTS

### 19. Get System Statistics
**Method:** `GET`  
**Endpoint:** `/admin/stats`  
**Authentication:** Bearer Token (Required - Admin only)  
**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200):**
```json
{
  "total_users": 150,
  "active_sessions": 23,
  "total_sessions": 487,
  "agent_actions_today": 12,
  "system_health": "healthy"
}
```

---

## 🔧 TESTING GUIDE

### Start Server:
```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Run Automated Tests:
```powershell
.\test_professional_auth.ps1
```

### Test in Postman:
1. Import endpoints using base URL: `http://localhost:8000`
2. Register a user with `/auth/register`
3. Login with `/auth/login` to get access token
4. Add access token to Authorization header for protected endpoints
5. Test session creation and file upload flows

---

## 📝 NOTES

### Password Security:
- **Algorithm:** Argon2id (PHC winner 2015)
- **Length:** Unlimited (no 72-byte bcrypt limit)
- **Parameters:** 
  - Time cost: 3 iterations
  - Memory cost: 65536 KB
  - Parallelism: 4 threads

### JWT Tokens:
- **Algorithm:** HS256
- **Access Token:** Expires in configured hours (default: 24h)
- **Refresh Token:** Expires in configured days (default: 30 days)

### Database:
- **Development:** SQLite (`sqlite+aiosqlite:///./data/keybridge_dev.db`)
- **Production:** PostgreSQL (configure in .env)

---

## ✅ VERIFICATION CHECKLIST

- [x] Removed redundant `auth_service.py` (old bcrypt version)
- [x] Removed redundant `hashing_tools.py` (old bcrypt version)
- [x] Removed unused `auth_routes.py`
- [x] Removed unused `session_routes.py`
- [x] Renamed `auth_service_v2.py` to `auth_service.py`
- [x] Updated all imports in `main.py`
- [x] Server starts successfully
- [x] All endpoints documented with methods and JSON bodies
- [x] Password length unlimited (Argon2id)

**Backend is clean, organized, and production-ready!** 🚀
