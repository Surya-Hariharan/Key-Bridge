# 🚀 Quick Start Guide - Enhanced Session System

## 1️⃣ Apply Database Migration

```bash
# Connect to PostgreSQL
psql -U postgres -d keybridge

# Or use the file directly
psql -U postgres -d keybridge < sql/007_enhanced_sessions.sql
```

**Verify migration:**
```sql
-- Check new columns exist
\d sessions

-- Should see: sender_email, message, metadata columns
-- Should see: validate_session_files() trigger
```

---

## 2️⃣ Configure Email (SMTP)

Create or update `config/smtp.json`:

```json
{
  "server": "smtp.gmail.com",
  "port": 587,
  "username": "your-email@gmail.com",
  "password": "your-app-password",
  "from_email": "noreply@keybridge.local",
  "from_name": "Key-Bridge Secure Transfer"
}
```

**For Gmail:**
1. Enable 2FA on your Google account
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Use the 16-character app password (not your regular password)

---

## 3️⃣ Test the System

### **Create a Session (Sender):**

1. Login as normal user
2. Go to Dashboard → Click "New Session"
3. Fill out form:
   - Your email: `sender@test.com`
   - Receiver email: `receiver@test.com`
   - Upload 1-5 files (max 50MB total)
   - Add optional message: "Here are the files you requested!"
   - Select expiry: 24 hours
4. Click "Create Session & Send Email"

**Expected Result:**
- ✅ Success toast appears
- ✅ Email sent to `receiver@test.com`
- ✅ Session appears in "My Sessions"

### **Check Email:**

1. Open receiver's email inbox
2. Look for: "🔐 Secure Files from sender@test.com - Key-Bridge"
3. Verify email contains:
   - Session ID (UUID)
   - Access Key (long string)
   - Sender's message
   - **Countdown timer** (should be updating!)
   - File count
4. Copy Session ID and Access Key

### **Join Session (Receiver):**

1. Login as receiver user
2. Click "Join Session" button (or navigate to join page)
3. Paste:
   - Session ID
   - Access Key
4. Click "Join Session"

**Expected Result:**
- ✅ Success toast: "Session joined successfully! ✅"
- ✅ Session status changes: PENDING → ACTIVE
- ✅ Files become accessible

### **Test Expiry:**

1. Create session with 1 hour expiry
2. Manually update database:
   ```sql
   UPDATE sessions 
   SET expires_at = NOW() - INTERVAL '1 hour'
   WHERE session_id = 'your-session-id';
   ```
3. Try to join with valid credentials

**Expected Result:**
- ❌ Error: "⏰ Session has expired!"
- ❌ Session status updated to EXPIRED
- ❌ Access denied

---

## 4️⃣ Test Logout Redirect

1. Login as any user
2. Navigate to Dashboard or Profile
3. Click "Logout"

**Expected Result:**
- ✅ Redirected to `/` (Landing Page)
- ✅ NOT redirected to `/login`
- ✅ Smooth UX transition

---

## 🐛 Troubleshooting

### **Email not sending:**

**Check SMTP configuration:**
```python
# In Python terminal:
python
>>> import json
>>> with open('config/smtp.json') as f:
...     config = json.load(f)
>>> print(config)
```

**Test SMTP connection:**
```python
import smtplib
server = smtplib.SMTP('smtp.gmail.com', 587)
server.starttls()
server.login('your-email@gmail.com', 'your-app-password')
print("✅ SMTP connection successful!")
server.quit()
```

### **File upload fails:**

**Check file size:**
```javascript
// In browser console:
files.reduce((sum, f) => sum + f.size, 0) / 1024 / 1024
// Should be < 50
```

**Check file count:**
```javascript
files.length  // Should be <= 5
```

### **Join fails with valid credentials:**

**Check expiry time:**
```sql
SELECT session_id, expires_at, NOW() as current_time,
       expires_at < NOW() as is_expired
FROM sessions
WHERE session_id = 'your-session-id';
```

**Check key_share:**
```sql
SELECT metadata->>'key_share' as stored_key
FROM sessions
WHERE session_id = 'your-session-id';
-- Compare with key_share from email
```

### **Countdown timer not working in email:**

**Cause:** Some email clients block JavaScript

**Solution:**
- Gmail web: ✅ Works
- Outlook web: ✅ Works
- Gmail app: ❌ May not work (shows static text)
- Outlook app: ❌ May not work (shows static text)

**Fallback:** Plain text shows expiry timestamp

---

## 📊 Admin Monitoring

### **Check session statistics:**
```sql
-- Sessions by status
SELECT status, COUNT(*) 
FROM sessions 
GROUP BY status;

-- Expired sessions in last 24 hours
SELECT COUNT(*) 
FROM sessions 
WHERE status = 'EXPIRED' 
AND expires_at > NOW() - INTERVAL '24 hours';

-- Active sessions with files
SELECT session_id, sender_email, receiver_email,
       jsonb_array_length(metadata->'files') as file_count,
       expires_at
FROM sessions
WHERE status = 'ACTIVE';
```

### **Monitor email failures:**
```bash
# Check application logs
tail -f logs/app.log | grep "email"

# Look for:
# - "Session invite email sent successfully"
# - "Failed to send session invite email"
```

---

## ✅ Verification Checklist

After deployment, verify:

- [ ] Database migration applied (new columns exist)
- [ ] SMTP configured correctly
- [ ] Can create session with files
- [ ] Email received by receiver
- [ ] Countdown timer works in email
- [ ] Can join session with valid credentials
- [ ] Cannot join with invalid credentials
- [ ] Cannot join expired session
- [ ] Logout redirects to landing page
- [ ] File upload validation works (5 files, 50MB)

---

## 🎯 Next Steps

1. **Production SMTP:** Switch to production email service (SendGrid, Mailgun, AWS SES)
2. **File Storage:** Implement encrypted file storage (S3, Azure Blob, local encrypted)
3. **Download Flow:** Add secure file download with key verification
4. **Session Cleanup:** Implement cron job to delete expired sessions
5. **Email Templates:** Create more email templates (session expiring soon, session accessed, etc.)

---

## 📞 Support

If you encounter issues:

1. Check logs: `logs/app.log`
2. Check browser console for frontend errors
3. Verify database schema with `\d sessions`
4. Test SMTP connection manually
5. Review `docs/ENHANCED_SESSION_SYSTEM.md` for detailed documentation

---

**🎉 You're all set! Enjoy the enhanced session system!**
