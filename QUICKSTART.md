# Key-Bridge Backend Setup - Quick Start

## ✅ Completed Setup Steps

1. ✅ **Virtual Environment**: Already activated
2. ✅ **Storage Directory**: `data/encrypted_messages/` created
3. ✅ **SMTP Configuration**: `config/smtp.json` configured (update with your email credentials)
4. ✅ **Master Key**: Generated and saved to `config/dev.env`
5. ✅ **Database Configuration**: `config/dev.env` updated with connection string

## 🔄 Next Step: Database Setup

You need to set up the PostgreSQL database. Run this command:

```powershell
.\scripts\setup_database.ps1
```

**What this does:**
- Creates the `keybridge` database
- Creates the `keybridge_user` with password `keybridge_pass`
- Executes all 5 SQL schema files:
  1. `001_create_schema.sql` - Users and authentication
  2. `002_seed_admin.sql` - Admin user (email: admin@keybridge.com, password: admin123)
  3. `003_sessions_schema.sql` - Session management and audit logs
  4. `004_crypto_enforcement.sql` - Diffie-Hellman keys and VRH tamper detection
  5. `005_file_encryption.sql` - File encryption and split-key management
- Verifies all tables were created successfully

**Note**: You'll be prompted for the PostgreSQL `postgres` user password.

## 🚀 After Database Setup

Once the database is ready, start the application:

```powershell
python backend/app/main.py
```

The server will start on `http://localhost:5000`

## 📧 SMTP Configuration (Optional)

To enable OOB email delivery for file encryption, update `config/smtp.json` with your email provider credentials:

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
1. Enable 2-Factor Authentication
2. Generate an App Password at: https://myaccount.google.com/apppasswords
3. Use the app password in the configuration

## 🧪 Quick Test

After starting the server, test the health endpoint:

```powershell
curl http://localhost:5000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2025-12-17T..."
}
```

## 📚 Documentation

- [SETUP.md](SETUP.md) - Comprehensive setup guide
- [CRYPTO_ENFORCEMENT.md](CRYPTO_ENFORCEMENT.md) - Cryptographic enforcement system
- [FILE_ENCRYPTION.md](FILE_ENCRYPTION.md) - Secure file encryption with split-key handling

## ⚠️ Security Notes

- **Master Key**: Generated and saved in `config/dev.env`
  - **DO NOT** commit this to version control
  - In production, use environment variables or HSM
  
- **Default Admin Credentials**: 
  - Email: `admin@keybridge.com`
  - Password: `admin123`
  - **CHANGE IMMEDIATELY** after first login

- **Database Password**: Default is `keybridge_pass`
  - Change in production environments

## 🆘 Troubleshooting

### PostgreSQL Not Found
If `psql` is not recognized:
```powershell
$env:PATH += ";C:\Program Files\PostgreSQL\18\bin"
```

### Database Already Exists
If you need to reset:
```powershell
psql -U postgres -c "DROP DATABASE keybridge;"
.\scripts\setup_database.ps1
```

### Port 5000 Already in Use
Find and kill the process:
```powershell
Get-NetTCPConnection -LocalPort 5000
Stop-Process -Id <PID>
```

## 🎯 Current Configuration

- **Database**: `keybridge`
- **DB User**: `keybridge_user`
- **DB Password**: `keybridge_pass`
- **Connection**: `postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge`
- **Master Key**: Configured in `config/dev.env`
- **Storage**: `data/encrypted_messages/`
- **Port**: 5000 (Flask default)
