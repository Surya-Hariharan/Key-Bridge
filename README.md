# Key-Bridge

## Secure File Sharing with Cryptographic Enforcement and Split-Key Protection

A production-grade secure file sharing system implementing X25519 Diffie-Hellman key exchange with Variable Round Hash tamper detection and split-key encryption.

## 🔬 Core Features

This project implements a comprehensive secure file sharing system:

1. **X25519 Diffie-Hellman Key Exchange** - Modern elliptic curve cryptography for secure key agreement
2. **Variable Round Hash (VRH)** - Tamper detection with 100-10,000 rounds of SHA-256
3. **Split-Key File Encryption** - AES-256-GCM with keys split between database and OOB email
4. **Session Management** - Complete lifecycle management with audit logging
5. **Role-Based Access Control** - Admin and user roles with permission enforcement

## 🏗️ Architecture

### Core Components

- **Flask 3.0 Application** - RESTful API with raw PostgreSQL access
- **PostgreSQL Database** - Direct psycopg2 connection pooling (no ORM)
- **X25519 Cryptography** - Server-side DH key agreement
- **AES-256-GCM** - Authenticated encryption with 12-byte nonces
- **SMTP Email** - Out-of-band key fragment delivery
- **Audit Logging** - Complete operation trail

### Security Features

- **X25519 Elliptic Curve DH** - 32-byte ephemeral keys, never stored
- **Variable Round Hash** - Entropy-based tamper detection (100-10,000 rounds)
- **Split-Key Encryption** - Server half encrypted, client half via email
- **AES-256-GCM** - Authenticated encryption with integrity verification
- **HKDF-SHA256** - Key derivation from shared secrets
- **JWT Authentication** - Stateless token-based access control
- **Argon2id Password Hashing** - Memory-hard password storage
- **Audit Logging** - All operations tracked with user context

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- Git

### 1. Clone and Setup

```bash
git clone <repository-url>
cd Key-Bridge
cp .env.template .env
```

### 2. Configure Environment

Edit `.env` with your settings:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:password@db:5432/dhresearch

# Security
SECRET_KEY=your-256-bit-secret-key-here
SERVER_MASTER_KEY=your-server-master-key-here

# Groq AI Configuration
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama3-70b-8192
AI_PROVIDER=groq

# Email (MailHog for development)
MAIL_HOST=mailhog
MAIL_PORT=1025
MAIL_FROM=system@dhresearch.local

# Redis
REDIS_URL=redis://redis:6379/0

# CORS
CORS_ORIGINS=["http://localhost:3000","http://localhost:8080"]
```

### 3. Start Services

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Check service status
docker-compose ps
```

### 4. Initialize Database

```bash
# Run migrations
docker-compose exec app alembic upgrade head

# Verify database
docker-compose exec db psql -U user -d dhresearch -c "\dt"
```

### 5. Access Services

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MailHog UI**: http://localhost:8025
- **Health Check**: http://localhost:8000/health

## 📡 API Usage

### Authentication

```bash
# Register user
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword",
    "first_name": "John",
    "last_name": "Doe"
  }'

# Verify email (check MailHog for code)
curl -X POST "http://localhost:8000/auth/verify-email" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "verification_code": "123456"
  }'

# Login
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword"
  }'
```

### Session Management

```bash
# Create session (requires Bearer token)
curl -X POST "http://localhost:8000/sessions" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "recipient_email": "recipient@example.com",
    "document_name": "sensitive-document.pdf",
    "expires_hours": 24
  }'

# Upload file with session
curl -X POST "http://localhost:8000/sessions/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/document.pdf" \
  -F "recipient_email=recipient@example.com" \
  -F "document_name=Document Name" \
  -F "expires_hours=24"
```

### File Access (No Auth Required)

```bash
# Verify access with key halves
curl -X POST "http://localhost:8000/sessions/access" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-uuid-here",
    "half_inband": "ABCD1234",
    "half_oob": "EFGH5678"
  }'

# Download file
curl -X POST "http://localhost:8000/sessions/download" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-uuid-here",
    "half_inband": "ABCD1234",
    "half_oob": "EFGH5678"
  }' --output decrypted_file
```

### AI Agent Monitoring

```bash
# Get risk assessments
curl -X GET "http://localhost:8000/agent/assessments" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Assess specific session
curl -X POST "http://localhost:8000/agent/assess/{session_id}" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Get agent actions history
curl -X GET "http://localhost:8000/agent/actions" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🔧 Development

### Local Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Configure Python environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install in development mode
pip install -e .

# Run locally (ensure services are running in Docker)
python app/main.py

# Or use Docker Compose for full stack
docker-compose up
```

### Database Migrations

```bash
# Generate new migration
docker-compose exec app alembic revision --autogenerate -m "Description"

# Apply migrations
docker-compose exec app alembic upgrade head

# Rollback migration
docker-compose exec app alembic downgrade -1
```

### Running Tests

```bash
# Run all tests
docker-compose exec app pytest

# Run with coverage
docker-compose exec app pytest --cov=app

# Run specific test file
docker-compose exec app pytest tests/test_crypto_service.py -v
```

### Background Tasks

```bash
# Monitor Celery workers
docker-compose exec worker celery -A app.tasks.celery_app worker --loglevel=info

# Monitor Celery beat scheduler
docker-compose exec beat celery -A app.tasks.celery_app beat --loglevel=info

# Inspect tasks
docker-compose exec worker celery -A app.tasks.celery_app inspect active
```

## 🔒 Security Considerations

### Cryptographic Implementation

- **X25519 ECDH**: Modern elliptic curve with ~128-bit security
- **AES-256-GCM**: Authenticated encryption with 256-bit keys
- **HKDF-SHA256**: Key derivation with strong entropy expansion
- **HMAC-SHA256**: Message authentication for key half verification

### Production Deployment

1. **Environment Security**:
   - Use secure random values for all keys
   - Enable TLS/SSL for all communications
   - Implement proper firewall rules
   - Use secrets management systems

2. **Database Security**:
   - Enable PostgreSQL SSL
   - Use connection pooling limits
   - Implement database encryption at rest
   - Regular security updates

3. **Application Security**:
   - JWT token expiration policies
   - Rate limiting on API endpoints
   - Input validation and sanitization
   - Comprehensive audit logging

## 🤖 AI Agent System

### Risk Assessment Features

- **Behavioral Analysis**: Session duration, access patterns, timing
- **AI-Powered Detection**: Groq LLaMA 3 language model for intelligent pattern recognition
- **Threat Intelligence**: Email domain reputation, geographic analysis
- **Automated Response**: Session suspension, rekeying, notifications

### AI Integration

The AI agent uses Groq's LLaMA 3 70B model for:
- Natural language risk analysis
- Contextual threat assessment
- Intelligent recommendation generation
- Advanced pattern recognition
- Email domain reputation data

### Autonomous Actions

1. **Risk Levels**:
   - **Minimal** (0.0-0.2): Normal monitoring
   - **Low** (0.2-0.4): Enhanced logging
   - **Medium** (0.4-0.6): Alert notifications
   - **High** (0.6-0.8): Owner notifications + monitoring
   - **Critical** (0.8-1.0): Automatic session suspension

2. **Action Types**:
   - `SUSPEND_SESSION`: Immediately block access
   - `REKEY_SESSION`: Generate new keys and notify users
   - `NOTIFY_OWNER`: Send security alerts
   - `BLOCK_ACCESS`: Prevent further access attempts

## 📊 Monitoring & Observability

### Health Checks

- **Application**: `GET /health`
- **Database**: Connection pool status
- **Redis**: Cache connectivity
- **Celery**: Worker and beat status

### Metrics

- Active sessions count
- User registration rates
- Agent action frequencies
- Error rates by endpoint
- Response time percentiles

### Logging

Structured logging with:
- Request/response tracing
- Security event auditing
- Performance metrics
- Error tracking with context

## 🧪 Research Applications

### Academic Use Cases

1. **Cryptographic Protocol Analysis**:
   - DH parameter security evaluation
   - Key derivation function comparison
   - Split-key protocol performance analysis

2. **Machine Learning Security**:
   - Anomaly detection model tuning
   - Behavioral pattern recognition
   - Threat intelligence integration

3. **System Architecture Research**:
   - Microservice security patterns
   - Async task processing performance
   - Container orchestration efficiency

### Data Collection

- Session lifecycle metrics
- Cryptographic operation timings
- ML model performance statistics
- User behavior analytics (anonymized)

## 🤝 Contributing

### Development Workflow

1. Fork the repository
2. Create feature branch
3. Implement changes with tests
4. Update documentation
5. Submit pull request

### Code Standards

- **Python**: Black formatting, Type hints, Docstrings
- **Testing**: pytest with 90%+ coverage
- **Security**: OWASP guidelines compliance
- **Documentation**: Comprehensive API docs

## 📝 License

MIT License - see LICENSE file for details.

## 🙋‍♂️ Support

For research collaboration or technical support:

- **Issues**: GitHub Issues tracker
- **Documentation**: `/docs` endpoint when running
- **Research Inquiries**: Contact repository maintainers

## 🔬 Research Papers

This implementation supports research in:

- Applied cryptography protocols
- Machine learning security applications  
- Distributed system security architecture
- Human-computer interaction in security

---

**Note**: This is a research project. For production deployment, conduct thorough security auditing and penetration testing.