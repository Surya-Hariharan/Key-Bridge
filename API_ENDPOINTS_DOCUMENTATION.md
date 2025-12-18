# Key-Bridge Backend API Endpoints Documentation

## Summary of All Endpoints (24 Total)

### Public Endpoints (No Authentication Required)

#### 1. GET /health
- **Description**: Health check endpoint
- **Auth**: None
- **Request Body**: None
- **Response**: `{"status": "healthy", "database": "connected", "service": "key-bridge-backend", "timestamp": "..."}`

#### 2. GET /api/info
- **Description**: API information
- **Auth**: None
- **Request Body**: None
- **Response**: `{"name": "...", "version": "...", "description": "...", "framework": "...", "database": "..."}`

---

### Authentication Endpoints

#### 3. POST /auth/register
- **Description**: Register a new user
- **Auth**: None
- **Request Body**:
```json
{
  "email": "user@example.com",
  "password": "Password@123"
}
```
- **Response**: `{"message": "User registered successfully", "user": {...}}`

#### 4. POST /auth/login
- **Description**: Login user
- **Auth**: None
- **Request Body**:
```json
{
  "email": "user@example.com",
  "password": "Password@123"
}
```
- **Response**: `{"access_token": "...", "refresh_token": "...", "token_type": "bearer", "user": {...}}`

#### 5. POST /auth/refresh
- **Description**: Refresh access token
- **Auth**: None
- **Request Body**:
```json
{
  "refresh_token": "eyJhbGci..."
}
```
- **Response**: `{"access_token": "...", "token_type": "bearer"}`

#### 6. GET /auth/me
- **Description**: Get current user info
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"user": {...}}`

#### 7. POST /auth/change-password
- **Description**: Change user password
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "current_password": "OldPassword@123",
  "new_password": "NewPassword@123"
}
```
- **Response**: `{"message": "Password changed successfully", "note": "..."}`

---

### Session Management Endpoints

#### 8. POST /sessions/create
- **Description**: Create a new session (sender only)
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "receiver_email": "receiver@example.com",
  "expires_hours": 24,
  "file_name": "document.pdf",
  "file_size": 1024000,
  "encrypted_key": "base64_encrypted_key",
  "metadata": {"key": "value"}
}
```
- **Note**: Only `receiver_email` is required. Other fields are optional.
- **Response**: `{"message": "Session created successfully", "session": {...}}`

#### 9. GET /sessions/<session_id>/status
- **Description**: Get session status
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"session": {...}}`

#### 10. POST /sessions/<session_id>/suspend
- **Description**: Suspend a session
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "reason": "Reason for suspension"
}
```
- **Response**: `{"message": "Session suspended successfully", "session_id": "..."}`

#### 11. POST /sessions/<session_id>/activate
- **Description**: Activate a suspended session (receiver only)
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"message": "Session activated successfully", "session": {...}}`

#### 12. POST /sessions/<session_id>/complete
- **Description**: Mark session as complete
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"message": "Session completed successfully", "session": {...}}`

#### 13. GET /sessions/my-sessions
- **Description**: Get all sessions for current user
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"sessions": [...]}`

#### 14. GET /sessions/<session_id>/audit
- **Description**: Get session audit logs
- **Auth**: Bearer Token (Required) + ADMIN role
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"audit_logs": [...]}`

---

### Admin Endpoints (Require ADMIN Role)

#### 15. GET /admin/users
- **Description**: Get all users (admin only)
- **Auth**: Bearer Token (Required) + ADMIN role
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"users": [...], "total": 10}`

#### 16. POST /admin/mitm/ingest
- **Description**: Ingest MITM attack data (admin only)
- **Auth**: Bearer Token (Required) + ADMIN role
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "session_id": "uuid",
  "attack_type": "mitm_detected",
  "intercepted_data": "...",
  "source_ip": "192.168.1.1",
  "metadata": {}
}
```
- **Response**: `{"message": "MITM data ingested successfully", "event_id": "..."}`

#### 17. GET /admin/mitm/statistics
- **Description**: Get MITM attack statistics (admin only)
- **Auth**: Bearer Token (Required) + ADMIN role
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"statistics": {...}}`

#### 18. POST /admin/cleanup/trigger
- **Description**: Manually trigger cleanup tasks (admin only)
- **Auth**: Bearer Token (Required) + ADMIN role
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "cleanup_type": "expired_sessions"
}
```
- **Response**: `{"message": "Cleanup triggered successfully", "results": {...}}`

---

### Internal/System Endpoints

#### 19. POST /internal/sessions/<session_id>/validate-integrity
- **Description**: Validate session cryptographic integrity
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "checksum": "sha256_hash",
  "verification_data": "..."
}
```
- **Response**: `{"valid": true, "integrity_status": "..."}`

#### 20. GET /internal/sessions/<session_id>/crypto-status
- **Description**: Get session cryptographic status
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: `{"crypto_status": {...}}`

---

### File Transfer Endpoints

#### 21. POST /sessions/<session_id>/upload
- **Description**: Upload encrypted file to session
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`, `Content-Type: multipart/form-data`
- **Request Body**: multipart/form-data with file field
- **Form Data**:
  - `file`: The encrypted file to upload
  - `file_hash`: SHA256 hash of the file
  - `encrypted_key`: Encrypted encryption key
- **Response**: `{"message": "File uploaded successfully", "file_id": "..."}`

#### 22. POST /sessions/<session_id>/access
- **Description**: Request access to session (receiver only)
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "access_key": "private_key_or_password"
}
```
- **Response**: `{"message": "Access granted", "session_key": "..."}`

#### 23. GET /sessions/<session_id>/download
- **Description**: Download encrypted file from session
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**: None
- **Response**: Binary file data

#### 24. POST /sessions/<session_id>/revoke-key
- **Description**: Revoke session encryption key
- **Auth**: Bearer Token (Required)
- **Headers**: `Authorization: Bearer <token>`
- **Request Body**:
```json
{
  "reason": "Security concern"
}
```
- **Response**: `{"message": "Key revoked successfully", "revocation_id": "..."}`

---

## Authentication Flow

1. Register: `POST /auth/register`
2. Login: `POST /auth/login` → Get `access_token` and `refresh_token`
3. Use `access_token` in `Authorization: Bearer <token>` header for protected endpoints
4. When token expires, use `POST /auth/refresh` with `refresh_token` to get new `access_token`

## Role-Based Access

- **NORMAL_USER**: Can access all non-admin endpoints
- **ADMIN**: Can access all endpoints including `/admin/*` endpoints

## Testing Commands Format

```powershell
# Set token variable
$token = "your_access_token_here"

# GET request
Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:5000/endpoint" -Method GET -Headers @{"Authorization"="Bearer $token"}

# POST request with JSON body
Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:5000/endpoint" -Method POST -Headers @{"Authorization"="Bearer $token"; "Content-Type"="application/json"} -Body '{"key":"value"}'

# POST request with file upload
$form = @{
    file = Get-Item -Path "C:\path\to\file.txt"
    file_hash = "sha256hash"
}
Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:5000/sessions/SESSION_ID/upload" -Method POST -Headers @{"Authorization"="Bearer $token"} -Form $form
```
