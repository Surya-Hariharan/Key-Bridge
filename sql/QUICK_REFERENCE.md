# SQL Quick Reference

## Common Commands

### Database Connection
```powershell
# Connect to database
psql -U postgres -d keybridge

# Run SQL file
psql -U postgres -d keybridge -f sql/init_database.sql

# Run SQL command
psql -U postgres -d keybridge -c "SELECT * FROM users;"
```

### Migration Commands
```powershell
# Fresh install (run all migrations)
psql -U postgres -d keybridge -f sql/init_database.sql

# Reset database (WARNING: Destroys all data!)
psql -U postgres -d keybridge -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
psql -U postgres -d keybridge -f sql/init_database.sql
```

### Maintenance Queries
```sql
-- Expire old sessions
SELECT expire_old_sessions();

-- Clean expired tokens
SELECT clean_expired_refresh_tokens();

-- Check active sessions
SELECT session_id, sender_email, receiver_email, status, expires_at
FROM sessions
WHERE status IN ('PENDING', 'ACTIVE')
ORDER BY created_at DESC;

-- View recent audit logs
SELECT action, resource_type, status, created_at
FROM audit_logs
ORDER BY created_at DESC
LIMIT 50;

-- Check user count
SELECT COUNT(*) as total, 
       COUNT(*) FILTER (WHERE role = 'ADMIN') as admins,
       COUNT(*) FILTER (WHERE is_active = TRUE) as active
FROM users;
```

### Debugging Queries
```sql
-- Check if tables exist
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public';

-- Check if functions exist
SELECT routine_name 
FROM information_schema.routines 
WHERE routine_schema = 'public';

-- Check if triggers exist
SELECT trigger_name, event_object_table 
FROM information_schema.triggers 
WHERE trigger_schema = 'public';

-- Check custom types
SELECT typname 
FROM pg_type 
WHERE typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')
AND typtype = 'e';
```

## File Execution Order

1. `001_init_database.sql` - Extensions & Types
2. `002_users_table.sql` - Users & Auth
3. `003_sessions_table.sql` - Sessions
4. `004_audit_logs.sql` - Audit Trail
5. `005_functions.sql` - Business Logic
6. `006_triggers.sql` - Automation
7. `007_seed_data.sql` - Initial Data

**OR** just run: `init_database.sql` (runs all in order)

## Default Credentials

| User | Email | Password | Role |
|------|-------|----------|------|
| Admin | admin@keybridge.local | Admin@123 | ADMIN |
| Demo | demo@keybridge.local | Demo@123 | NORMAL_USER |

⚠️ **Change these before production!**
