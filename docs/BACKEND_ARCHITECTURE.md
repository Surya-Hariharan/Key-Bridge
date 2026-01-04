# 🔧 KeyBridge Backend Architecture

<div align="center">

```ascii
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║     ⚡ FLASK BACKEND WITH CRYPTOGRAPHIC SECURITY ⚡          ║
║                                                               ║
║     RESTful API | Modular Services | Enterprise-Grade         ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-black?style=for-the-badge&logo=flask)](https://flask.palletsprojects.com/)
[![Security](https://img.shields.io/badge/Security-Military--Grade-red?style=for-the-badge&logo=security)](https://www.python.org/dev/peps/pep-0272/)

</div>

---

## 🏗️ Architecture Overview

KeyBridge backend is built with **Flask**, following a clean **Service-Oriented Architecture** with separation of concerns, modular design, and cryptographic security at its core.

```mermaid
graph TB
    subgraph "🌐 Client Layer"
        A[React Frontend]
        B[Mobile App]
        C[API Clients]
    end
    
    subgraph "🔒 Security Middleware"
        D[CORS Handler]
        E[Rate Limiter]
        F[JWT Authenticator]
        G[Request Validator]
    end
    
    subgraph "🎯 API Layer"
        H[Auth Endpoints]
        I[Session Endpoints]
        J[File Endpoints]
        K[Admin Endpoints]
    end
    
    subgraph "⚙️ Service Layer"
        L[Auth Service]
        M[Session Service]
        N[File Encryption Service]
        O[Crypto Service]
        P[Admin Service]
    end
    
    subgraph "💾 Data Layer"
        Q[Database Manager]
        R[PostgreSQL]
        S[File Storage]
    end
    
    subgraph "🔐 Cryptography Layer"
        T[AES-256-GCM]
        U[Diffie-Hellman]
        V[Argon2id]
        W[HMAC-SHA256]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    G --> I
    G --> J
    G --> K
    H --> L
    I --> M
    J --> N
    K --> P
    L --> Q
    M --> Q
    N --> Q
    P --> Q
    Q --> R
    N --> S
    M --> O
    O --> T
    O --> U
    L --> V
    O --> W
    
    style A fill:#e1f5ff
    style D fill:#ffd43b
    style E fill:#ffd43b
    style F fill:#ffd43b
    style Q fill:#ff6b6b
    style R fill:#ff6b6b
    style T fill:#51cf66
    style U fill:#51cf66
    style V fill:#51cf66
    style W fill:#51cf66
```

---

## 📁 Project Structure

```
app/
├── 🔧 main.py                    # Flask application & routes
├── 🗄️ database.py                # Database manager with ACID
├── 📦 __init__.py                # Package initializer
│
├── ⚙️ config/                    # Configuration management
│   ├── __init__.py
│   └── settings.py               # Environment settings
│
├── 🎯 services/                  # Business logic layer
│   ├── admin_service.py          # Admin operations
│   ├── auth_service.py           # Authentication & authorization
│   ├── cleanup_service.py        # Session cleanup tasks
│   ├── crypto_enforcement_service.py  # MITM detection
│   ├── crypto_service.py         # Core cryptography
│   ├── dh_key_exchange_service.py     # Diffie-Hellman
│   ├── file_encryption_service.py     # File encryption
│   ├── oob_email_service.py      # Out-of-band email
│   ├── session_service.py        # Session management
│   └── signing_service.py        # Digital signatures
│
├── 🛠️ utils/                     # Utility functions
│   ├── audit.py                  # Audit logging
│   ├── avatar.py                 # Avatar generation
│   ├── decorators.py             # Custom decorators
│   ├── jwt_utils.py              # JWT token handling
│   ├── logger.py                 # Structured logging
│   ├── otp.py                    # OTP generation
│   ├── password.py               # Password hashing
│   ├── scheduler.py              # Background tasks
│   ├── split_key.py              # Key splitting
│   └── vrh.py                    # Virtual Rendezvous Hash
│
├── 👷 workers/                   # Background workers
│   ├── __init__.py
│   └── email_worker.py           # Email queue processor
│
└── 🧪 tests/                     # Test suites
    ├── integration/              # Integration tests
    └── unit/                     # Unit tests
```

---

## 🎯 Core Components

### 1️⃣ **Flask Application (main.py)**

The central application file that orchestrates all components:

```python
from flask import Flask, request, jsonify, g
from flask_cors import CORS
from flask_limiter import Limiter

app = Flask(__name__)

# Security middleware
CORS(app, supports_credentials=True)
limiter = Limiter(app, key_func=get_remote_address)

# Initialize database pool
db_manager.init_pool(
    database_url=settings.DB_URL,
    min_connections=1,
    max_connections=10
)
```

**Key Features:**
- 🌐 CORS with credentials support
- ⏱️ Rate limiting (1000/hour, 100/minute)
- 🗄️ Connection pooling
- 📝 Structured logging
- 🔐 JWT authentication
- ⚠️ Error handling

---

### 2️⃣ **Database Manager (database.py)**

ACID-compliant database operations with connection pooling:

```python
class DatabaseManager:
    """PostgreSQL connection manager with ACID guarantees"""
    
    @contextmanager
    def get_cursor(self, cursor_factory=RealDictCursor):
        """
        Context manager for ACID-compliant database operations
        - Atomicity: All operations commit together
        - Consistency: Constraints enforced
        - Isolation: READ COMMITTED isolation level
        - Durability: WAL ensures persistence
        """
        conn = None
        cursor = None
        try:
            conn = self.get_connection()
            conn.set_isolation_level(
                psycopg2.extensions.ISOLATION_LEVEL_READ_COMMITTED
            )
            cursor = conn.cursor(cursor_factory=cursor_factory)
            yield cursor
            conn.commit()  # Atomicity & Durability
        except Exception as e:
            if conn:
                conn.rollback()  # Atomicity
            raise
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.put_connection(conn)
```

---

## 🔐 Security Services

### 🎫 **Authentication Service**

Handles user registration, login, and token management:

```python
class AuthService:
    @staticmethod
    def register_user(email: str, password: str) -> Dict:
        """
        Register new user with Argon2id password hashing
        
        Security Features:
        - Email validation & normalization
        - Argon2id (time_cost=3, memory_cost=65536, parallelism=4)
        - OTP email verification
        - Audit logging
        """
        password_hash = argon2.hash(password)
        # Create user in database...
        
    @staticmethod
    def login(email: str, password: str) -> Dict:
        """
        Authenticate user and issue JWT token
        
        Security Features:
        - Constant-time password comparison
        - JWT with expiration (24 hours)
        - Last login tracking
        - Failed attempt logging
        """
        if argon2.verify(password, user['password_hash']):
            token = jwt.encode({
                'user_id': user['id'],
                'exp': datetime.utcnow() + timedelta(hours=24)
            }, settings.JWT_SECRET)
            return {'token': token, 'user': user}
```

**Authentication Flow:**
```
1. User submits credentials
   ↓
2. Validate email format
   ↓
3. Fetch user from database
   ↓
4. Verify password (constant-time)
   ↓
5. Generate JWT token
   ↓
6. Update last_login_at
   ↓
7. Log audit trail
   ↓
8. Return token + user data
```

---

### 🔒 **Crypto Service**

Core cryptographic operations using industry-standard algorithms:

```python
class CryptoService:
    """Military-grade cryptographic operations"""
    
    @staticmethod
    def generate_dh_keypair() -> Tuple[int, int]:
        """
        Generate Diffie-Hellman key pair
        - Group: 2048-bit MODP (RFC 3526)
        - Private key: 256-bit random
        - Public key: g^private mod p
        """
        
    @staticmethod
    def encrypt_file_aes_gcm(
        plaintext: bytes,
        key: bytes
    ) -> Tuple[bytes, bytes, bytes]:
        """
        Encrypt file with AES-256-GCM
        
        Parameters:
        - Algorithm: AES-256-GCM
        - Key size: 256 bits
        - IV size: 96 bits (12 bytes)
        - Tag size: 128 bits (16 bytes)
        
        Returns:
        - ciphertext: Encrypted data
        - iv: Initialization vector
        - tag: Authentication tag
        """
        iv = os.urandom(12)
        cipher = AESGCM(key)
        ciphertext = cipher.encrypt(iv, plaintext, None)
        return ciphertext, iv, tag
```

**Cryptographic Stack:**
```
┌─────────────────────────────────────┐
│  Application Layer                  │
├─────────────────────────────────────┤
│  🔐 AES-256-GCM (File Encryption)   │
│  🔑 Diffie-Hellman (Key Exchange)   │
│  🔏 Argon2id (Password Hashing)     │
│  ✍️ HMAC-SHA256 (Message Auth)      │
│  🎲 CSPRNG (Random Generation)      │
├─────────────────────────────────────┤
│  Python Cryptography Library        │
├─────────────────────────────────────┤
│  OpenSSL Backend                    │
└─────────────────────────────────────┘
```

---

### 📨 **Session Service**

Manages secure file transfer sessions with MITM detection:

```python
class SessionService:
    @staticmethod
    def create_session(
        sender_id: str,
        receiver_email: str,
        files_data: List[Dict],
        approach: str = 'oob'
    ) -> Dict:
        """
        Create secure file transfer session
        
        Process:
        1. Validate receiver exists
        2. Generate session UUID
        3. Generate key share for receiver
        4. Initialize crypto enforcement (VRH)
        5. Store encrypted metadata
        6. Send OOB email notification
        7. Create audit log
        
        Security:
        - Session expires in 24 hours
        - Key split between email and database
        - VRH hash for MITM detection
        - Atomic transaction (all-or-nothing)
        """
        
    @staticmethod
    def join_session(
        session_id: str,
        receiver_id: str,
        key_share: str
    ) -> Optional[Dict]:
        """
        Join session with key validation
        
        Security:
        - Expiry validation
        - Key share verification
        - Receiver authorization
        - Status transition (PENDING → ACTIVE)
        - VRH validation
        - Row-level locking (isolation)
        """
```

---

### 🛡️ **MITM Detection Service**

Virtual Rendezvous Hash (VRH) for detecting man-in-the-middle attacks:

```python
class CryptoEnforcementService:
    @staticmethod
    def initialize_session_crypto(
        session_id: str,
        sender_id: str,
        receiver_id: str
    ) -> Dict:
        """
        Initialize cryptographic verification
        
        VRH Formula:
        VRH = SHA256(
            sender_pubkey || 
            receiver_pubkey || 
            session_id ||
            timestamp
        )
        
        Detection:
        - Store VRH hash in database
        - Validate on every file access
        - Flag session if mismatch
        - Alert admin + log audit
        """
        
    @staticmethod
    def validate_session_integrity(session_id: str) -> bool:
        """
        Validate session hasn't been compromised
        
        Checks:
        1. Fetch stored VRH hash
        2. Recompute from current keys
        3. Compare (constant-time)
        4. Log result
        5. Return validity
        """
```

**MITM Detection Flow:**
```
Session Creation:
┌──────────────────────────────────┐
│ 1. Generate DH keypairs          │
│ 2. Compute VRH hash              │
│ 3. Store in verification_records │
└──────────────────────────────────┘

Every File Access:
┌──────────────────────────────────┐
│ 1. Fetch stored VRH              │
│ 2. Recompute from current keys   │
│ 3. Compare hashes                │
│ 4. If mismatch → MITM detected!  │
│ 5. Flag session + alert admin    │
└──────────────────────────────────┘
```

---

### 📁 **File Encryption Service**

Handles file encryption, storage, and decryption:

```python
class FileEncryptionService:
    @staticmethod
    def encrypt_and_store_file(
        file_data: bytes,
        session_id: str,
        filename: str
    ) -> Dict:
        """
        Encrypt file with AES-256-GCM and store
        
        Process:
        1. Generate random 256-bit key
        2. Encrypt file with AES-GCM
        3. Store encrypted file
        4. Store encrypted key in database
        5. Compute SHA-256 hash for integrity
        6. Create file record
        
        Storage:
        - Files: data/encrypted_messages/
        - Naming: {session_id}_{file_id}.enc
        """
        
    @staticmethod
    def decrypt_file(file_id: str, user_id: str) -> bytes:
        """
        Decrypt file with authorization
        
        Security:
        1. Verify user authorized (sender/receiver)
        2. Verify session still active
        3. Validate VRH (MITM check)
        4. Decrypt file
        5. Verify SHA-256 integrity
        6. Log access
        7. Return plaintext
        """
```

---

## 🎯 API Endpoints

### 🔐 **Authentication Endpoints**

```
POST   /auth/register           # Register new user
POST   /auth/verify-otp         # Verify email with OTP
POST   /auth/login              # Login and get JWT
POST   /auth/logout             # Logout (invalidate token)
POST   /auth/refresh            # Refresh JWT token
GET    /auth/me                 # Get current user info
```

### 📨 **Session Endpoints**

```
POST   /sessions/create         # Create new session
POST   /sessions/join           # Join existing session
GET    /sessions/my-sessions    # Get user's sessions
GET    /sessions/{id}           # Get session details
PUT    /sessions/{id}/complete  # Mark session complete
DELETE /sessions/{id}           # Delete session
POST   /sessions/{id}/suspend   # Suspend session
```

### 📁 **File Endpoints**

```
POST   /files/upload            # Upload encrypted file
GET    /files/{id}/download     # Download file
GET    /files/{id}/preview      # Preview file metadata
DELETE /files/{id}              # Delete file
GET    /sessions/{id}/files     # List session files
```

### 👑 **Admin Endpoints**

```
GET    /admin/dashboard/summary # Dashboard statistics
GET    /admin/users             # List all users
GET    /admin/sessions          # List all sessions
GET    /admin/security/insights # Security analytics
GET    /admin/mitm/statistics   # MITM detection stats
DELETE /admin/users/{id}        # Delete user
PUT    /admin/users/{id}        # Update user
POST   /admin/purge             # Purge all data
```

---

## 🔒 Security Middleware

### 🎫 **JWT Authentication**

```python
@app.before_request
def authenticate_request():
    """
    Validate JWT token on protected routes
    
    Process:
    1. Extract token from Authorization header
    2. Decode and verify JWT
    3. Check expiration
    4. Fetch user from database
    5. Store in request context (g.user_id)
    """
    if request.endpoint in PROTECTED_ROUTES:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        try:
            payload = jwt.decode(token, settings.JWT_SECRET)
            g.user_id = payload['user_id']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
```

### ⏱️ **Rate Limiting**

```python
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["1000 per hour", "100 per minute"],
    storage_uri="memory://"
)

# Exempt OPTIONS requests (CORS preflight)
limiter.exempt(lambda: request.method == "OPTIONS")

# Specific endpoint limits
@app.route('/admin/users')
@limiter.limit("200 per minute")
def get_users():
    pass
```

**Rate Limit Strategy:**
```
Global Default:     1000/hour + 100/minute
Auth Endpoints:     50/15min (prevent brute force)
Admin Endpoints:    200/minute (higher limit)
File Upload:        100/15min (prevent abuse)
OPTIONS Requests:   Exempt (CORS preflight)
```

---

### 🌐 **CORS Configuration**

```python
CORS(app, resources={
    r"/*": {
        "origins": settings.ALLOWED_ORIGINS,
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True
    }
})
```

---

## 📝 Logging & Monitoring

### 📊 **Structured Logging**

```python
import structlog

logger = structlog.get_logger(__name__)

logger.info("User logged in", 
    user_id=user_id, 
    ip_address=request.remote_addr,
    timestamp=datetime.utcnow()
)

logger.error("Session creation failed",
    error=str(e),
    sender_id=sender_id,
    traceback=traceback.format_exc()
)
```

**Log Levels:**
- 🔵 **DEBUG:** Detailed information for debugging
- 🟢 **INFO:** General informational messages
- 🟡 **WARNING:** Warning messages (non-critical issues)
- 🔴 **ERROR:** Error messages (operation failed)
- ⚫ **CRITICAL:** Critical issues (system failure)

### 📋 **Audit Logging**

All sensitive operations are logged to `audit_logs` table:

```python
class AuditLogger:
    @staticmethod
    def log_event(
        action: str,
        resource_type: str,
        user_id: str,
        details: Dict = None
    ):
        """
        Log security-critical events
        
        Logged Actions:
        - USER_LOGIN, USER_LOGOUT
        - SESSION_CREATED, SESSION_JOINED
        - FILE_UPLOADED, FILE_DOWNLOADED
        - UNAUTHORIZED_ACCESS
        - MITM_DETECTED
        - ADMIN_ACTION
        """
```

---

## 🔄 Background Workers

### 📧 **Email Worker**

Processes email queue for OOB notifications:

```python
class EmailWorker:
    """
    Background worker for sending emails
    - OTP verification codes
    - Session invitations with key shares
    - MITM detection alerts
    - Admin notifications
    """
    
    def process_queue(self):
        """
        Process pending emails from queue
        
        Features:
        - Retry on failure (max 3 attempts)
        - Rate limiting to prevent spam
        - Template rendering
        - SMTP connection pooling
        """
```

### 🧹 **Cleanup Service**

Automatically cleans expired sessions:

```python
class CleanupService:
    @staticmethod
    def cleanup_expired_sessions():
        """
        Scheduled task to clean expired sessions
        
        Actions:
        1. Find sessions with expires_at < now
        2. Update status to EXPIRED
        3. Archive session data
        4. Delete encrypted files
        5. Log cleanup action
        
        Schedule: Every 1 hour
        """
```

---

## 🧪 Testing

### Unit Tests

```python
# tests/unit/test_crypto_service.py
def test_aes_encryption_decryption():
    """Test AES-256-GCM encryption/decryption"""
    plaintext = b"Secret message"
    key = os.urandom(32)
    
    ciphertext, iv, tag = CryptoService.encrypt_aes_gcm(plaintext, key)
    decrypted = CryptoService.decrypt_aes_gcm(ciphertext, key, iv, tag)
    
    assert decrypted == plaintext
```

### Integration Tests

```python
# tests/integration/test_session_flow.py
def test_complete_session_flow():
    """Test end-to-end session creation and file transfer"""
    # 1. Create session
    # 2. Upload file
    # 3. Join session
    # 4. Download file
    # 5. Complete session
    # 6. Verify audit logs
```

---

## 🚀 Deployment

### 🐳 **Docker Deployment**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app/ ./app/
COPY sql/ ./sql/

# Run application
CMD ["python", "-m", "app.main"]
```

### 📦 **Dependencies**

```txt
# Core Framework
Flask==3.0.0
Flask-CORS==4.0.0
Flask-Limiter==3.5.0

# Database
psycopg2-binary==2.9.9

# Cryptography
cryptography==41.0.7
argon2-cffi==23.1.0

# Authentication
PyJWT==2.8.0

# Logging
structlog==23.2.0

# Utilities
python-dotenv==1.0.0
```

---

## ⚙️ Configuration

### Environment Variables

```env
# Application
APP_ENV=production
DEBUG=False
SECRET_KEY=your-secret-key-here

# Database
DB_URL=postgresql://user:pass@localhost:5432/keybridge_db
DB_POOL_MIN=1
DB_POOL_MAX=10

# JWT
JWT_SECRET=your-jwt-secret-here
JWT_EXPIRY_HOURS=24

# Email (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# CORS
ALLOWED_ORIGINS=http://localhost:5173,https://keybridge.app

# Rate Limiting
RATE_LIMIT_ENABLED=True
RATE_LIMIT_GLOBAL=1000 per hour

# File Storage
MAX_FILE_SIZE=100MB
UPLOAD_FOLDER=data/encrypted_messages/
```

---

## 🎯 Best Practices

### ✅ DO's

- ✅ Use transactions for multi-step operations
- ✅ Validate all user input
- ✅ Log all security-critical events
- ✅ Use prepared statements (prevent SQL injection)
- ✅ Implement rate limiting on all endpoints
- ✅ Hash passwords with Argon2id
- ✅ Use HTTPS in production
- ✅ Keep dependencies updated
- ✅ Write unit and integration tests
- ✅ Use environment variables for secrets

### ❌ DON'Ts

- ❌ Never commit secrets to git
- ❌ Don't trust user input
- ❌ Avoid storing passwords in plain text
- ❌ Don't expose stack traces to users
- ❌ Never disable CORS without understanding
- ❌ Don't skip input validation
- ❌ Avoid long-running requests (use background workers)
- ❌ Don't log sensitive data (passwords, tokens)

---

## 🔗 Useful Resources

- 📖 [Flask Documentation](https://flask.palletsprojects.com/)
- 🔐 [OWASP Security Cheat Sheet](https://cheatsheetseries.owasp.org/)
- 🎓 [Python Cryptography Documentation](https://cryptography.io/)
- 📊 [REST API Best Practices](https://restfulapi.net/)
- 🛡️ [JWT.io](https://jwt.io/)

---

<div align="center">

**🎉 Backend Architecture Complete!**

</div>
