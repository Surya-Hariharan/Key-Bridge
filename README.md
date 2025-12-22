# Key-Bridge

**Secure End-to-End Encrypted File Transfer System**

Key-Bridge is a professional-grade secure file transfer platform featuring Diffie-Hellman key exchange, AES-256-GCM encryption, and MITM detection capabilities.

---

## 🔐 Features

### Security
- **Diffie-Hellman Key Exchange**: Secure cryptographic key establishment
- **AES-256-GCM Encryption**: Industry-standard authenticated encryption
- **Argon2id Password Hashing**: Memory-hard password protection
- **MITM Detection**: Cryptographic integrity verification
- **JWT Authentication**: Secure token-based authentication
- **Email-based OTP Verification**: Two-factor account security

### Dual-Mode Key Exchange
- **Secure Mode**: DH public key sent via encrypted email (OOB)
- **Direct Mode**: Direct key exchange for trusted networks

### File Management
- Split-key encryption with sender/receiver key fragments
- Configurable expiration and download limits
- Automated cleanup and maintenance
- Comprehensive audit logging

### Administration
- User management dashboard
- Security insights and monitoring
- MITM attack detection and reporting
- Session lifecycle management

---

## 🏗️ Architecture

### Backend Stack
- **Framework**: Flask 3.0
- **Database**: PostgreSQL with connection pooling
- **Caching**: Redis (for rate limiting)
- **Email**: SMTP (Gmail)
- **Authentication**: JWT with refresh tokens
- **Password Hashing**: Argon2id

### Frontend Stack
- **Framework**: React 18 + Vite
- **Routing**: React Router v6
- **State Management**: Zustand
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
