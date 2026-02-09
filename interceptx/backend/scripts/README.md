# Scripts Directory

Utility scripts for database initialization, user management, and system administration.

## Available Scripts

### initialize_database.py
Creates database tables and initial admin/operator users.

**Usage:**
```bash
python scripts/initialize_database.py
```

**Default Credentials:**
- Admin: `admin` / `secure123`
- Operator: `operator` / `monitor456`

⚠️ **Important:** Change default passwords after first login!

---

### verify_user_credentials.py
Verifies that users in the database have correct password hashes and tests password verification.

**Usage:**
```bash
python scripts/verify_user_credentials.py
```

**Output:**
- List of all users in database
- Password hash verification status
- Test login credentials

---

## Best Practices

1. **Database Initialization**
   - Run `initialize_database.py` only once during initial setup
   - Always change default passwords in production

2. **User Verification**
   - Run `verify_user_credentials.py` to troubleshoot login issues
   - Check password hash lengths (should be 60 characters for bcrypt)

3. **Security**
   - Never commit database credentials to version control
   - Use environment variables for sensitive configuration
