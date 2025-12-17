# Key-Bridge - README Summary

## ✅ Setup Status

All backend setup tasks are complete:

1. ✅ **Storage Directory**: `data/encrypted_messages/` created
2. ✅ **SMTP Configuration**: `config/smtp.json` configured
3. ✅ **Master Key**: Generated and saved to `config/dev.env`
4. ✅ **Database Configuration**: Connection string updated in `config/dev.env`
5. ⏳ **Database Setup**: Ready to run `.\scripts\setup_database.ps1`

## 🚀 Next Steps

### 1. Run Database Setup

```powershell
.\scripts\setup_database.ps1
```

You'll be prompted for the PostgreSQL `postgres` user password. This script will:
- Create the `keybridge` database
- Create `keybridge_user` with credentials
- Execute all 5 SQL schema files
- Verify table creation

### 2. Start the Application

```powershell
python backend/app/main.py
```

Server will start on `http://localhost:5000`

### 3. Test the Setup

```powershell
# Health check
curl http://localhost:5000/health

# Login with admin
curl -X POST http://localhost:5000/auth/login -H "Content-Type: application/json" -d '{\"email\":\"admin@keybridge.com\",\"password\":\"admin123\"}'
```

## 📚 Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Quick reference for current setup status
- **[SETUP.md](SETUP.md)** - Comprehensive setup guide with troubleshooting
- **[CRYPTO_ENFORCEMENT.md](CRYPTO_ENFORCEMENT.md)** - Cryptographic system documentation
- **[FILE_ENCRYPTION.md](FILE_ENCRYPTION.md)** - File encryption and split-key handling

## 🔐 Current Configuration

- **Database**: `keybridge`
- **DB User**: `keybridge_user`
- **DB Password**: `keybridge_pass`
- **Connection**: `postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge`
- **Master Key**: ✅ Configured in `config/dev.env`
- **SMTP**: Configured in `config/smtp.json` (update with your credentials)
- **Port**: 5000

## 📋 API Endpoints

### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - Login and get JWT token
- `POST /auth/refresh` - Refresh access token
- `GET /auth/me` - Get current user info
- `POST /auth/change-password` - Change password

### Sessions
- `POST /sessions/create` - Create new session
- `GET /sessions/<id>` - Get session status
- `POST /sessions/<id>/activate` - Activate session (receiver)
- `POST /sessions/<id>/complete` - Complete session
- `POST /sessions/<id>/suspend` - Suspend session

### File Encryption
- `POST /sessions/<id>/upload` - Upload and encrypt file
- `POST /sessions/<id>/access` - Request access with client key half
- `GET /sessions/<id>/download` - Download and decrypt file
- `POST /sessions/<id>/revoke-key` - Revoke key fragment

### Admin
- `GET /admin/users` - List all users (admin only)

### Internal
- `POST /internal/sessions/<id>/validate-integrity` - Validate VRH
- `GET /internal/sessions/<id>/crypto-status` - Check crypto setup

## 🧪 Test Workflow

```powershell
# 1. Register sender
$sender = Invoke-RestMethod -Method Post -Uri "http://localhost:5000/auth/register" -ContentType "application/json" -Body '{"email":"sender@test.com","password":"pass123","username":"sender"}'

# 2. Register receiver
$receiver = Invoke-RestMethod -Method Post -Uri "http://localhost:5000/auth/register" -ContentType "application/json" -Body '{"email":"receiver@test.com","password":"pass123","username":"receiver"}'

# 3. Sender creates session
$session = Invoke-RestMethod -Method Post -Uri "http://localhost:5000/sessions/create" -Headers @{Authorization="Bearer $($sender.access_token)"} -ContentType "application/json" -Body '{"receiver_email":"receiver@test.com"}'

# 4. Receiver activates session
$activation = Invoke-RestMethod -Method Post -Uri "http://localhost:5000/sessions/$($session.session_id)/activate" -Headers @{Authorization="Bearer $($receiver.access_token)"}

# 5. Sender uploads file
# (Create test file first)
"Test content" | Out-File test.txt
$form = @{
    file = Get-Item -Path test.txt
    private_key = $session.crypto.private_key
}
Invoke-RestMethod -Method Post -Uri "http://localhost:5000/sessions/$($session.session_id)/upload" -Headers @{Authorization="Bearer $($sender.access_token)"} -Form $form

# 6. Receiver checks email for client_key_half
# 7. Receiver accesses file
# 8. Receiver downloads file
```

## ⚠️ Security Reminders

- Default admin password is `admin123` - **CHANGE IMMEDIATELY**
- Master key in `config/dev.env` - **DO NOT COMMIT**
- Update SMTP credentials in `config/smtp.json`
- Database password is `keybridge_pass` - change in production

## 🆘 Need Help?

See [SETUP.md](SETUP.md) troubleshooting section or check:
- PostgreSQL service status
- Python dependencies installed
- Configuration files updated
- Firewall/port settings
