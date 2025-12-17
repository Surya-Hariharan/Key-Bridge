# Key-Bridge Setup Guide

Complete setup instructions for the Key-Bridge backend system.

## Prerequisites

- Python 3.9+
- PostgreSQL 18 (installed at `C:\Program Files\PostgreSQL\18`)
- Virtual environment activated

## Quick Setup (Automated)

### 1. Generate Master Key

```powershell
python scripts/generate_master_key.py
```

Follow the prompts to:
- Generate a 256-bit master key
- Optionally save to `config/dev.env`
- Generate a new JWT secret

### 2. Set Up Database

```powershell
.\scripts\setup_database.ps1
```

This script will:
- Create the `keybridge` database
- Create the `keybridge_user` with password
- Execute all 5 SQL schema files in order
- Verify table creation

**Note**: You'll be prompted for the PostgreSQL `postgres` user password.

### 3. Update Configuration

Edit `config/dev.env` and verify:

```env
DB_URL=postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge
JWT_SECRET=<generated-secret>
MASTER_KEY=<generated-key>
```

### 4. Start the Application

```powershell
python backend/app/main.py
```

The server will start on `http://localhost:5000`

---

## Manual Setup (Step-by-Step)

### Step 1: Virtual Environment

```powershell
# Already activated (venv is active)
python --version  # Verify Python 3.9+
```

### Step 2: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 3: PostgreSQL Setup

#### Create Database and User

```powershell
# Add PostgreSQL to PATH
$env:PATH += ";C:\Program Files\PostgreSQL\18\bin"

# Connect to PostgreSQL (will prompt for password)
psql -U postgres

# In psql shell:
CREATE USER keybridge_user WITH PASSWORD 'keybridge_pass';
CREATE DATABASE keybridge OWNER keybridge_user;
GRANT ALL PRIVILEGES ON DATABASE keybridge TO keybridge_user;
\q
```

#### Execute Schema Files

```powershell
# 1. Create users and refresh tokens tables
psql -U keybridge_user -d keybridge -f sql/001_create_schema.sql

# 2. Seed admin user
psql -U keybridge_user -d keybridge -f sql/002_seed_admin.sql

# 3. Create sessions and audit logs
psql -U keybridge_user -d keybridge -f sql/003_sessions_schema.sql

# 4. Add crypto enforcement (DH keys, VRH)
psql -U keybridge_user -d keybridge -f sql/004_crypto_enforcement.sql

# 5. Add file encryption (encrypted files, key fragments)
psql -U keybridge_user -d keybridge -f sql/005_file_encryption.sql
```

#### Verify Setup

```powershell
psql -U keybridge_user -d keybridge -c "\dt"
```

Expected tables:
- users
- refresh_tokens
- sessions
- audit_logs
- dh_keys
- vrh_records
- encrypted_files
- key_fragments
- oob_deliveries

### Step 4: Generate Cryptographic Keys

```powershell
python scripts/generate_master_key.py
```

This generates:
- **Master Key**: 32-byte (256-bit) key for encrypting server-side key halves
- **JWT Secret**: For signing authentication tokens

### Step 5: Configure Environment

Edit `config/dev.env`:

```env
ENV=dev
APP_NAME=Key-Bridge
DB_URL=postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge
JWT_SECRET=<your-generated-jwt-secret>
MASTER_KEY=<your-generated-master-key>
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
```

### Step 6: Configure SMTP

Edit `config/smtp.json`:

```json
{
  "host": "smtp.gmail.com",
  "port": 587,
  "use_tls": true,
  "username": "your-email@gmail.com",
  "password": "your-app-password",
  "from_email": "noreply@keybridge.example.com",
  "from_name": "Key-Bridge Security"
}
```

**For Gmail:**
1. Enable 2FA on your Google account
2. Generate an App Password: https://myaccount.google.com/apppasswords
3. Use the app password in `smtp.json`

### Step 7: Create Storage Directories

```powershell
# Already created:
# - data/encrypted_messages/
```

### Step 8: Start the Server

```powershell
python backend/app/main.py
```

Server starts on: `http://localhost:5000`

---

## Verification

### 1. Health Check

```powershell
curl http://localhost:5000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2025-12-17T10:00:00Z"
}
```

### 2. Database Connection

```powershell
python -c "import psycopg2; conn = psycopg2.connect('postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge'); print('✓ Database connected')"
```

### 3. Test Admin Login

```powershell
curl -X POST http://localhost:5000/auth/login `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"admin@keybridge.com\",\"password\":\"admin123\"}'
```

Expected: JWT access token returned

### 4. Check Tables

```powershell
psql -U keybridge_user -d keybridge -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
```

Expected output:
```
     tablename      
--------------------
 audit_logs
 dh_keys
 encrypted_files
 key_fragments
 oob_deliveries
 refresh_tokens
 sessions
 users
 vrh_records
(9 rows)
```

---

## Testing

### End-to-End File Encryption Test

```powershell
# 1. Register sender
$sender = curl -X POST http://localhost:5000/auth/register `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"sender@test.com\",\"password\":\"pass123\",\"username\":\"sender\"}' | ConvertFrom-Json

$senderToken = $sender.access_token

# 2. Register receiver
$receiver = curl -X POST http://localhost:5000/auth/register `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"receiver@test.com\",\"password\":\"pass123\",\"username\":\"receiver\"}' | ConvertFrom-Json

$receiverToken = $receiver.access_token

# 3. Sender creates session
$session = curl -X POST http://localhost:5000/sessions/create `
  -H "Authorization: Bearer $senderToken" `
  -H "Content-Type: application/json" `
  -d '{\"receiver_email\":\"receiver@test.com\"}' | ConvertFrom-Json

$sessionId = $session.session_id
$senderPrivateKey = $session.crypto.private_key

# 4. Receiver activates session
$activation = curl -X POST "http://localhost:5000/sessions/$sessionId/activate" `
  -H "Authorization: Bearer $receiverToken" | ConvertFrom-Json

$receiverPrivateKey = $activation.crypto.private_key

# 5. Sender uploads file
echo "Test content" > test_file.txt

curl -X POST "http://localhost:5000/sessions/$sessionId/upload" `
  -H "Authorization: Bearer $senderToken" `
  -F "file=@test_file.txt" `
  -F "private_key=$senderPrivateKey"

# 6. Check receiver's email for client_key_half
# (In real scenario, receiver gets email with key)

# 7. Receiver accesses file with key half
curl -X POST "http://localhost:5000/sessions/$sessionId/access" `
  -H "Authorization: Bearer $receiverToken" `
  -H "Content-Type: application/json" `
  -d '{\"client_key_half\":\"<key-from-email>\"}'

# 8. Receiver downloads file
curl -X GET "http://localhost:5000/sessions/$sessionId/download" `
  -H "Authorization: Bearer $receiverToken" `
  --output downloaded_file.txt
```

---

## Troubleshooting

### Database Connection Fails

**Error**: `psycopg2.OperationalError: connection refused`

**Fix**:
1. Verify PostgreSQL is running:
   ```powershell
   Get-Service -Name postgresql*
   ```
2. Check connection string in `config/dev.env`
3. Verify database exists:
   ```powershell
   psql -U postgres -c "\l" | Select-String "keybridge"
   ```

### Master Key Not Found

**Error**: `WARNING: Master key not configured`

**Fix**:
```powershell
python scripts/generate_master_key.py
```
Choose "y" to save to `config/dev.env`

### Email Not Sending

**Error**: `SMTPAuthenticationError`

**Fix**:
1. For Gmail, use App Password (not account password)
2. Enable "Less secure app access" or use OAuth2
3. Verify SMTP settings in `config/smtp.json`
4. Test with:
   ```powershell
   python -c "import smtplib; smtplib.SMTP('smtp.gmail.com', 587).starttls(); print('✓ SMTP connected')"
   ```

### SQL Schema Errors

**Error**: `relation "users" already exists`

**Fix**:
Drop and recreate database:
```powershell
psql -U postgres -c "DROP DATABASE keybridge;"
psql -U postgres -c "CREATE DATABASE keybridge OWNER keybridge_user;"
# Re-run schema files
```

### Port Already in Use

**Error**: `Address already in use: 5000`

**Fix**:
```powershell
# Find process using port 5000
Get-NetTCPConnection -LocalPort 5000 | Select-Object OwningProcess

# Kill process
Stop-Process -Id <PID>
```

---

## Configuration Reference

### Environment Variables (config/dev.env)

| Variable | Description | Example |
|----------|-------------|---------|
| ENV | Environment name | `dev` |
| APP_NAME | Application name | `Key-Bridge` |
| DB_URL | PostgreSQL connection string | `postgresql://user:pass@localhost/db` |
| JWT_SECRET | Secret for JWT signing | `<random-64-chars>` |
| MASTER_KEY | Master key for file encryption | `<hex-64-chars>` |
| SMTP_HOST | SMTP server hostname | `smtp.gmail.com` |
| SMTP_PORT | SMTP server port | `587` |

### SMTP Configuration (config/smtp.json)

| Field | Description | Example |
|-------|-------------|---------|
| host | SMTP server | `smtp.gmail.com` |
| port | SMTP port | `587` (TLS) or `465` (SSL) |
| use_tls | Enable TLS | `true` |
| username | SMTP username | `your-email@gmail.com` |
| password | SMTP password/app password | `<app-password>` |
| from_email | Sender email address | `noreply@keybridge.com` |
| from_name | Sender display name | `Key-Bridge Security` |

---

## Security Checklist

Before deploying to production:

- [ ] Change default passwords
- [ ] Generate strong JWT secret
- [ ] Generate and securely store master key
- [ ] Configure SMTP with app-specific password
- [ ] Enable SSL/TLS for database connections
- [ ] Set up firewall rules
- [ ] Enable audit logging
- [ ] Configure backup strategy
- [ ] Set file size limits
- [ ] Enable rate limiting
- [ ] Review and restrict file permissions
- [ ] Set up monitoring and alerts

---

## Next Steps

1. **Review Documentation**:
   - [CRYPTO_ENFORCEMENT.md](CRYPTO_ENFORCEMENT.md)
   - [FILE_ENCRYPTION.md](FILE_ENCRYPTION.md)

2. **Test All Endpoints**:
   - Authentication: `/auth/register`, `/auth/login`
   - Sessions: `/sessions/create`, `/sessions/activate`
   - Files: `/sessions/<id>/upload`, `/sessions/<id>/download`

3. **Configure Production**:
   - Set up production database
   - Configure SSL certificates
   - Set up reverse proxy (nginx)
   - Configure HSM for master key

4. **Deploy**:
   - Use Docker Compose: `docker-compose up`
   - Or deploy to cloud platform

---

## Support

For issues or questions:
- Check troubleshooting section above
- Review error logs in `audit_logs` table
- Consult API documentation
- Check GitHub issues
