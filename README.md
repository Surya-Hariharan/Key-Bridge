# 🔐 KeyBridge - Military-Grade Secure File Transfer Platform

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg?style=for-the-badge&logo=python)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-3.0-black.svg?style=for-the-badge&logo=flask)](https://flask.palletsprojects.com/)
[![React](https://img.shields.io/badge/React-18.2-cyan.svg?style=for-the-badge&logo=react)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue.svg?style=for-the-badge&logo=postgresql)](https://postgresql.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)
[![Security](https://img.shields.io/badge/Security-Military--Grade-red.svg?style=for-the-badge&logo=security)](https://www.nist.gov/)

A production-ready secure file transfer platform featuring **military-grade end-to-end encryption**, **Diffie-Hellman key exchange**, **MITM detection**, and **ACID-compliant database architecture**. KeyBridge enables users to send encrypted files with cryptographic verification, uncertainty quantification, and real-time security monitoring.

<div align="center">

![Status](https://img.shields.io/badge/Status-Production%20Ready-success?style=for-the-badge)
![E2E Encrypted](https://img.shields.io/badge/E2E-Encrypted-blue?style=for-the-badge)
![MITM Detection](https://img.shields.io/badge/MITM-Detection-purple?style=for-the-badge)

</div>

---

## 🌟 Key Features

### 🔒 **Military-Grade Cryptography**
- **Diffie-Hellman Key Exchange**: 2048-bit MODP Group (RFC 3526) for secure key derivation
- **AES-256-GCM Encryption**: Authenticated encryption with 256-bit keys, 96-bit IVs, 128-bit tags
- **Argon2id Password Hashing**: Memory-hard hashing (time=3, memory=64MB, parallelism=4)
- **HMAC-SHA256**: Message authentication codes for data integrity
- **CSPRNG**: Cryptographically secure random number generation (os.urandom)

### 🛡️ **MITM Detection & Verification**
- **Virtual Rendezvous Hash (VRH)**: SHA-256 fingerprinting for session integrity
- **Public Key Verification**: Automatic detection of man-in-the-middle attacks
- **Session Integrity Validation**: Real-time cryptographic verification on every file access
- **Admin Alerts**: Automatic notifications on detected attacks
- **Audit Trail**: Comprehensive logging of all security events

### 🔐 **Out-of-Band Key Sharing**
- **Email-Based Key Distribution**: Half of decryption key sent via encrypted email (OOB)
- **Split-Key Architecture**: Key fragments stored separately (database + email)
- **OTP Email Verification**: Two-factor authentication for account security
- **Secure Session Links**: One-time session URLs with embedded key shares
- **Expiration Controls**: Time-based session expiry (default 24 hours)

### 🗄️ **ACID-Compliant Database**
- **Atomicity**: All-or-nothing transaction commits with automatic rollbacks
- **Consistency**: CHECK constraints, foreign keys, triggers for data validation
- **Isolation**: Configurable isolation levels (READ_COMMITTED, SERIALIZABLE)
- **Durability**: WAL (Write-Ahead Logging) for crash recovery
- **Connection Pooling**: 1-10 concurrent PostgreSQL connections
- **Row-Level Locking**: Prevents race conditions in concurrent operations

### 🎯 **Production-Ready Full Stack**
- **REST API Backend**: Flask-based API with rate limiting (1000/hour, 100/min)
- **Interactive Frontend**: React 18 with Framer Motion animations
- **Real-Time Updates**: 60-second polling for session status
- **Admin Dashboard**: Live security metrics, MITM stats, user management
- **Docker Support**: Containerized deployment with docker-compose
- **Comprehensive Monitoring**: Drift detection, performance metrics, audit logs

---

## 📊 System Architecture

KeyBridge employs a **7-layer security architecture** combining cryptographic protocols, application security, and database integrity:

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 1: Transport Security (HTTPS/TLS 1.3)                │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 2: Authentication (JWT + Argon2id + OTP)             │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 3: Authorization (RBAC + Session Permissions)        │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 4: Cryptography (DH + AES-256-GCM + HMAC)            │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 5: MITM Detection (VRH + Key Fingerprinting)         │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 6: Application Security (Rate Limiting + Validation) │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 7: Data Security (ACID + Encryption + Audit)         │
└─────────────────────────────────────────────────────────────┘
```

For detailed architecture diagrams and technical documentation, see:
- 📖 [**PROJECT_OVERVIEW.md**](./docs/PROJECT_OVERVIEW.md) - Complete system architecture
- 🗄️ [**DATABASE_ARCHITECTURE.md**](./docs/DATABASE_ARCHITECTURE.md) - Database schema & ACID compliance
- 🔧 [**BACKEND_ARCHITECTURE.md**](./docs/BACKEND_ARCHITECTURE.md) - Flask backend & API endpoints
- ⚛️ [**FRONTEND_ARCHITECTURE.md**](./docs/FRONTEND_ARCHITECTURE.md) - React components & UI/UX

---

## 📁 Project Structure

```
KeyBridge/
├── 📁 app/                          # 🖥️ Flask Backend Application
│   ├── main.py                      # Main Flask app & routes
│   ├── database.py                  # Database manager with ACID
│   ├── 📁 config/                   # Configuration management
│   │   └── settings.py              # Environment settings
│   ├── 📁 services/                 # Business logic layer
│   │   ├── auth_service.py          # Authentication & authorization
│   │   ├── session_service.py       # Session management
│   │   ├── crypto_service.py        # Core cryptography (DH, AES)
│   │   ├── file_encryption_service.py # File encryption/decryption
│   │   ├── crypto_enforcement_service.py # MITM detection (VRH)
│   │   ├── admin_service.py         # Admin operations
│   │   ├── oob_email_service.py     # Out-of-band email
│   │   └── cleanup_service.py       # Scheduled cleanup tasks
│   ├── 📁 utils/                    # Utility functions
│   │   ├── jwt_utils.py             # JWT token handling
│   │   ├── password.py              # Argon2id hashing
│   │   ├── logger.py                # Structured logging
│   │   ├── audit.py                 # Audit logging
│   │   ├── vrh.py                   # VRH calculation
│   │   └── split_key.py             # Key splitting
│   ├── 📁 workers/                  # Background workers
│   │   └── email_worker.py          # Email queue processor
│   └── 📁 tests/                    # Test suites
│       ├── unit/                    # Unit tests
│       └── integration/             # Integration tests
│
├── 📁 frontend/                     # ⚛️ React Web Interface
│   ├── 📁 src/                      # React source code
│   │   ├── App.jsx                  # Root component
│   │   ├── 📁 pages/                # Page components
│   │   │   ├── Home.jsx
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── CreateSession.jsx
│   │   │   ├── JoinSession.jsx
│   │   │   ├── SessionDetail.jsx
│   │   │   └── AdminDashboard.jsx
│   │   ├── 📁 components/           # Reusable components (35+)
│   │   │   ├── AnimatedNavbar.jsx
│   │   │   ├── SessionCard.jsx
│   │   │   ├── FileUpload.jsx
│   │   │   ├── StatsCard.jsx
│   │   │   ├── Aurora.jsx           # Background effects
│   │   │   └── ChromaGrid.jsx
│   │   ├── 📁 services/             # API integration
│   │   │   ├── api.js               # Axios client
│   │   │   ├── auth.js              # Auth API
│   │   │   ├── session.js           # Session API
│   │   │   └── admin.js             # Admin API
│   │   ├── 📁 store/                # State management
│   │   │   └── authStore.js         # Zustand auth store
│   │   └── 📁 lib/                  # Utilities
│   │       └── utils.js             # Helper functions
│   ├── package.json                 # Node.js dependencies
│   ├── vite.config.js               # Vite configuration
│   └── tailwind.config.js           # Tailwind CSS config
│
├── 📁 sql/                          # 🗄️ Database Schemas
│   └── 📁 schema/
│       ├── 01_initialize_database.sql
│       ├── 02_create_core_tables.sql
│       ├── 03_create_session_tables.sql
│       ├── 04_create_audit_tables.sql
│       ├── 05_create_indexes.sql
│       ├── 06_create_functions.sql
│       ├── 07_create_triggers.sql
│       ├── 08_create_views.sql
│       ├── 09_insert_seed_data.sql
│       ├── 10_acid_compliance.sql
│       └── REBUILD_DATABASE.sql
│
├── 📁 config/                       # ⚙️ Configuration Files
│   ├── dev.env                      # Development config
│   ├── prod.env                     # Production config
│   ├── logging.conf                 # Logging config
│   └── smtp.json                    # SMTP config
│
├── 📁 scripts/                      # 🔧 Utility Scripts
│   ├── setup_database.ps1           # Database initialization
│   ├── create_admin_user.py         # Create admin account
│   ├── test_api_endpoints.py        # API testing
│   └── verify_password_security.py  # Security validation
│
├── 📁 docs/                         # 📚 Documentation
│   ├── PROJECT_OVERVIEW.md          # Complete project guide
│   ├── DATABASE_ARCHITECTURE.md     # Database documentation
│   ├── BACKEND_ARCHITECTURE.md      # Backend documentation
│   ├── FRONTEND_ARCHITECTURE.md     # Frontend documentation
│   ├── VIRTUAL_ENV_SETUP.md         # Environment setup
│   └── ACID_COMPLIANCE.md           # ACID implementation
│
├── 📁 data/                         # 📦 Application Data
│   ├── encrypted_messages/          # Encrypted files storage
│   └── tokens/                      # Token cache
│
├── 📁 logs/                         # 📝 Application Logs
│   └── app.log
│
├── 📁 src/                          # 🔐 Core Cryptography
│   ├── 📁 aead/
│   │   └── aes_gcm.py               # AES-256-GCM implementation
│   └── 📁 dh/
│       ├── dh_keygen.py             # DH key generation
│       ├── dh_exchange.py           # DH key exchange
│       └── dh_kdf.py                # Key derivation function
│
├── 📄 requirements.txt              # Python dependencies
├── 📄 docker-compose.yml            # Docker orchestration
├── 📄 Dockerfile                    # Docker image config
├── 📄 LICENSE                       # MIT License
└── 📄 README.md                     # This file
```

---

## � Quick Start

### Prerequisites
- Python 3.11+ | Node.js 18+ | PostgreSQL 16+

### Installation

**Complete setup guide:** [VIRTUAL_ENV_SETUP.md](./docs/VIRTUAL_ENV_SETUP.md)

```bash
# Clone repository
git clone https://github.com/Surya-Hariharan/Key-Bridge.git
cd Key-Bridge

# Backend setup
python -m venv venv
venv\Scripts\activate  # Windows | source venv/bin/activate (Linux/Mac)
pip install -r requirements.txt

# Database setup
psql -U postgres -d keybridge_db -f sql/schema/REBUILD_DATABASE.sql

# Frontend setup
cd frontend
npm install

# Run application
# Terminal 1: python -m app.main
# Terminal 2: npm run dev
```

**Access:** Frontend at `http://localhost:5173` | Backend at `http://localhost:5000`

---

## 📖 Documentation

- 📘 [Project Overview](./docs/PROJECT_OVERVIEW.md) - Complete system architecture
- 🗄️ [Database Architecture](./docs/DATABASE_ARCHITECTURE.md) - Schema & ACID compliance
- 🔧 [Backend Guide](./docs/BACKEND_ARCHITECTURE.md) - Flask API documentation
- ⚛️ [Frontend Guide](./docs/FRONTEND_ARCHITECTURE.md) - React components & state
- 🐍 [Environment Setup](./docs/VIRTUAL_ENV_SETUP.md) - Detailed installation guide

---

## 🔐 Security Features

| Component | Implementation | Spec |
|-----------|---------------|------|
| **Key Exchange** | Diffie-Hellman | 2048-bit RFC 3526 |
| **Encryption** | AES-256-GCM | NIST FIPS 197 |
| **Password Hashing** | Argon2id | OWASP Standard |
| **MITM Detection** | VRH (Verification Record Hash) | SHA-256 |
| **Authentication** | JWT Tokens | HS256 |

---

## 🗺️ Roadmap

**v1.0** (Current)
- ✅ E2E Encryption | ✅ MITM Detection | ✅ Admin Dashboard | ✅ ACID Database

**v2.0** (Planned)
- 🔄 WebSocket Real-time | 🔄 2FA Authentication | 🔄 Multi-file Operations

**v3.0** (Future)
- 🔄 Zero-knowledge Architecture | 🔄 Quantum-resistant Cryptography

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

```bibtex
@software{keybridge_2026,
  author = {Surya Hariharan},
  title = {KeyBridge: Military-Grade Secure File Transfer Platform},
  year = {2026},
  url = {https://github.com/Surya-Hariharan/Key-Bridge}
}
```

---

## 📞 Contact & Support

- **Author**: Surya Hariharan
- **Email**: suryahariharan2006@gmail.com
- **LinkedIn**: [Surya HA](https://www.linkedin.com/in/surya-ha-9a0a5a291/)
- **GitHub**: [Surya-Hariharan](https://github.com/Surya-Hariharan)
- **Project Repository**: [KeyBridge](https://github.com/Surya-Hariharan/Key-Bridge)

### Get Involved
- ⭐ **Star** the repository if you find it useful
- 🐛 **Report bugs** via [GitHub Issues](https://github.com/Surya-Hariharan/Key-Bridge/issues)
- 💡 **Request features** via [GitHub Discussions](https://github.com/Surya-Hariharan/Key-Bridge/discussions)
- 📝 **Contribute** - See [Contributing Guidelines](#-contributing)
- 💬 **Join the community** - Share your use cases and feedback

---

<div align="center">

**⭐ Star this repository if it helped secure your file transfers! ⭐**

Built with 🔐 for secure communication and data protection

![Made with Python](https://img.shields.io/badge/Made%20with-Python-blue?style=for-the-badge&logo=python)
![Powered by Flask](https://img.shields.io/badge/Powered%20by-Flask-black?style=for-the-badge&logo=flask)
![Secured by Cryptography](https://img.shields.io/badge/Secured%20by-Cryptography-red?style=for-the-badge&logo=letsencrypt)

---

**🔐 KeyBridge** - *Bridging Security and Usability in File Transfer*

[⬆ Back to Top](#-keybridge---military-grade-secure-file-transfer-platform)

</div>
- **Styling**: TailwindCSS
- **HTTP Client**: Axios

### Database Schema
11 core tables with comprehensive relationships:
- Users & Authentication (users, otp_codes, refresh_tokens)
- Sessions & Keys (sessions, dh_keys, key_fragments)
- Files & Transactions (files, transactions, vrh_records)
- Security & Auditing (audit_logs, security_logs)

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 13+
- Node.js 18+
- Gmail account (for email sending)

### Backend Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/Surya-Hariharan/Key-Bridge.git
   cd Key-Bridge
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # or
   source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and set:
   # - Database credentials
   # - JWT secret
   # - SMTP credentials (Gmail App Password)
   # - Master encryption key
   ```

5. **Initialize database**
   ```bash
   # Set PostgreSQL password
   $env:PGPASSWORD='your_postgres_password'
   
   # Run database rebuild
   psql -U postgres -d keybridge -f sql/schema/REBUILD_DATABASE.sql
   ```

6. **Start backend server**
   ```bash
   python app/main.py
   ```
   Server runs at: `http://127.0.0.1:5000`

### Frontend Setup

1. **Navigate to frontend**
   ```bash
   cd frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```
   Frontend runs at: `http://localhost:5173`

### Default Credentials

**Admin Account**
- Email: `admin@keybridge.local`
- Password: `Admin@KeyBridge2025`

**Test User**
- Email: `testuser@gmail.com`
- Password: `TestUser@2025`

⚠️ **Change these passwords immediately in production!**

---

## 📧 Email Configuration

Key-Bridge uses Gmail SMTP for sending OTP verification and session invitation emails.

### Get Gmail App Password

1. Enable 2-Step Verification on your Google account
2. Go to https://myaccount.google.com/apppasswords
3. Generate an App Password for "Mail"
4. Copy the 16-character password
5. Update `.env`:
   ```env
   SMTP_USERNAME=your-email@gmail.com
   SMTP_PASSWORD=your-16-char-app-password
   ```

See [docs/setup/email-setup.md](docs/setup/email-setup.md) for detailed instructions.

---

## 🧪 Testing

### Run Backend Tests
```bash
# Password security tests
python scripts/verify_password_security.py

# OTP functionality tests
python scripts/test_otp_fix.py

# API endpoint tests (requires running server)
python scripts/test_api_endpoints.py
```

### Run Frontend Tests
```bash
cd frontend
npm run test
```

---

## 📁 Project Structure

```
Key-Bridge/
├── app/                    # Backend application
│   ├── config/            # Configuration & settings
│   ├── services/          # Business logic services
│   ├── utils/             # Utility functions
│   ├── workers/           # Background workers (email)
│   ├── database.py        # Database connection manager
│   └── main.py            # Flask application entry point
│
├── frontend/              # React frontend
│   └── src/
│       ├── components/    # Reusable UI components
│       ├── pages/         # Page components
│       ├── services/      # API client
│       ├── store/         # State management (Zustand)
│       └── main.jsx       # Frontend entry point
│
├── sql/                   # Database schemas
│   └── schema/
│       ├── 00_init_database.sql
│       ├── 01_users.sql
│       ├── 02_sessions.sql
│       └── ...            # Additional schema files
│
├── scripts/               # Utility scripts
│   ├── verify_password_security.py
│   ├── test_otp_fix.py
│   └── test_api_endpoints.py
│
├── config/                # Configuration files
│   ├── dev.env           # Development environment
│   └── smtp.json         # SMTP configuration
│
├── data/                  # Data storage
│   └── encrypted_messages/
│
├── .env                   # Environment variables (not in git)
├── .env.example           # Environment template
├── requirements.txt       # Python dependencies
└── docker-compose.yml     # Docker configuration
```

---

## 🔒 Security

### Password Protection
- **Algorithm**: Argon2id (winner of Password Hashing Competition 2015)
- **Parameters**: m=65536 (64MB), t=3, p=4
- **Salt**: 16 bytes per password (unique, auto-generated)
- **Storage**: Only hashed passwords stored, never plain-text
- **Verification**: Constant-time comparison (timing attack prevention)

### Encryption
- **File Encryption**: AES-256-GCM (authenticated encryption)
- **Key Exchange**: X25519 Diffie-Hellman
- **Key Derivation**: HKDF-SHA256
- **Split-Key Architecture**: Sender + Receiver key fragments

### Authentication
- **Tokens**: JWT with RS256 signing
- **Refresh Tokens**: Secure, revocable, database-backed
- **Session Management**: Automatic expiration and cleanup
- **Rate Limiting**: Protection against brute-force attacks

### MITM Detection
- **VRH System**: Verification Record Hash for integrity checking
- **Crypto Enforcement**: Mandatory end-to-end encryption validation
- **Audit Logging**: Comprehensive security event tracking

See [SECURITY_PASSWORD_IMPLEMENTATION.txt](SECURITY_PASSWORD_IMPLEMENTATION.txt) for detailed security documentation.

---

## 📚 API Documentation

### Base URL
- Development: `http://127.0.0.1:5000`
- Production: `https://your-domain.com/api`

### Authentication
All protected endpoints require a JWT token in the `Authorization` header:
```
Authorization: Bearer <access_token>
```

### Key Endpoints

#### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - User login
- `POST /auth/verify-otp` - Verify email OTP
- `GET /auth/me` - Get current user
- `POST /auth/change-password` - Change password

#### Sessions
- `POST /sessions/create` - Create new session
- `POST /sessions/join` - Join existing session
- `GET /sessions/my-sessions` - Get user's sessions
- `POST /sessions/<id>/upload` - Upload file
- `GET /sessions/<id>/download` - Download file

#### Admin
- `GET /admin/dashboard/summary` - Dashboard statistics
- `GET /admin/users` - List all users
- `GET /admin/sessions` - List all sessions
- `GET /admin/security/insights` - Security insights

Full API documentation: See [QA_COMPREHENSIVE_REPORT.txt](QA_COMPREHENSIVE_REPORT.txt)

---

## 🐳 Docker Deployment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

---

## 🛠️ Development

### Backend Development
```bash
# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run in development mode
python app/main.py
```

### Frontend Development
```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build
```

### Database Migrations
```bash
# Rebuild entire database (WARNING: Deletes all data)
psql -U postgres -d keybridge -f sql/schema/REBUILD_DATABASE.sql

# Add new migration
# Create new file in sql/schema/ following numbering convention
```

---

## 📋 Environment Variables

### Required Variables
```env
# Application
ENV=development
APP_NAME=Key-Bridge
APP_PORT=5000

# Security
JWT_SECRET=your-secret-key-here
MASTER_KEY=your-32-byte-hex-key-here

# Database
DB_URL=postgresql://user:password@localhost:5432/keybridge

# SMTP Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

See `.env.example` for complete configuration options.

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Authors

- **Surya Hariharan** - [GitHub](https://github.com/Surya-Hariharan)

---

## 🙏 Acknowledgments

- Argon2 password hashing library
- Flask web framework
- React and Vite development teams
- PostgreSQL database
- TailwindCSS styling framework

---

## 📞 Support

For issues and questions:
- GitHub Issues: https://github.com/Surya-Hariharan/Key-Bridge/issues
- Email: support@keybridge.com

---

**Built with ❤️ for secure file sharing**
