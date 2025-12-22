# Email Setup Guide

Key-Bridge uses Gmail SMTP to send email notifications for:
- **OTP verification** during user registration
- **Session invitations** when users are invited to secure sessions
- **DH public key sharing** in secure mode (out-of-band delivery)

## Prerequisites

- A Gmail account
- 2-Step Verification enabled on your Google account
- Gmail App Password generated

## Why App Passwords?

Gmail **App Passwords** are different from your regular Gmail password:

| Feature | Regular Password | App Password |
|---------|-----------------|--------------|
| **Purpose** | Login to Gmail web/mobile | Third-party app authentication |
| **Format** | Your chosen password | 16-character generated code |
| **Security** | Protected by 2FA | Limited to specific app |
| **Revocation** | Changes Gmail access | Can revoke without changing password |
| **Usage** | Gmail login only | SMTP authentication only |

**Important**: App Passwords are NOT the same as backup codes (8-digit codes for 2FA recovery).

## Step-by-Step Setup

### Step 1: Enable 2-Step Verification

1. Go to your [Google Account Security page](https://myaccount.google.com/security)
2. Under "Signing in to Google," click **2-Step Verification**
3. Follow the prompts to enable 2-Step Verification
4. Complete the setup (usually requires phone verification)

### Step 2: Generate App Password

1. Visit [Google App Passwords](https://myaccount.google.com/apppasswords)
2. You may need to sign in again
3. At the bottom, under "App passwords":
   - Select app: **Mail**
   - Select device: **Other (Custom name)**
   - Enter name: **Key-Bridge**
4. Click **Generate**
5. Google will display a 16-character password like: `abcd efgh ijkl mnop`
6. **Copy this password** (you won't see it again!)

### Step 3: Update Configuration

#### Option A: Update .env File

Edit your `.env` file:

```env
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=abcdefghijklmnop  # No spaces!
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
```

**Important**: Remove spaces from the App Password when pasting.

#### Option B: Update smtp.json (Legacy)

If your app uses `config/smtp.json`:

```json
{
  "host": "smtp.gmail.com",
  "port": 587,
  "username": "your-email@gmail.com",
  "password": "abcdefghijklmnop",
  "use_tls": true,
  "from_email": "Key-Bridge <noreply@keybridge.com>",
  "from_name": "Key-Bridge Security"
}
```

### Step 4: Test Email Configuration

Run the SMTP configuration test:

```bash
python scripts/test_smtp_config.py
```

Expected output:
```
✓ SMTP configuration loaded successfully
✓ All required fields present: host, port, username, password, use_tls
✓ Configuration valid
```

### Step 5: Test OTP Email Sending

Run the OTP test suite:

```bash
python scripts/test_otp_fix.py
```

This will:
1. Connect to the database
2. Create a test OTP
3. Send an OTP email (if SMTP is configured)
4. Verify OTP functionality

### Step 6: Test Full Registration Flow

1. Start the Flask backend:
   ```bash
   python app/main.py
   ```

2. Start the React frontend:
   ```bash
   cd frontend
   npm run dev
   ```

3. Navigate to `http://localhost:5173`
4. Click "Register" and create a new account
5. Check your email inbox for the OTP verification code
6. Enter the OTP to complete registration

## Troubleshooting

### Error: "Username and Password not accepted"

**Cause**: Using regular Gmail password instead of App Password

**Solution**:
- Generate an App Password at https://myaccount.google.com/apppasswords
- Update `.env` with the 16-character App Password (no spaces)
- Restart the Flask server

### Error: "2-Step Verification is not turned on"

**Cause**: 2-Step Verification not enabled on your Google account

**Solution**:
1. Go to https://myaccount.google.com/security
2. Enable 2-Step Verification
3. Then generate App Password

### Error: "SMTPAuthenticationError: (535, b'5.7.8 Username and Password not accepted')"

**Cause**: One of:
- Wrong username (not your full Gmail address)
- Wrong App Password
- Spaces in the App Password
- Using backup codes instead of App Password

**Solution**:
- Verify `SMTP_USERNAME` is your full Gmail address (`user@gmail.com`)
- Verify `SMTP_PASSWORD` is 16 characters with no spaces
- Generate a new App Password if needed

### Error: "KeyError: 'server'"

**Cause**: Code using `config['server']` instead of `config['host']`

**Solution**: This was fixed in `app/workers/email_worker.py`. Update to latest code.

### Emails Not Arriving

**Possible Causes**:
1. **Spam folder**: Check your spam/junk folder
2. **Gmail security**: Gmail may block the first few emails from a new app
3. **Firewall**: Port 587 may be blocked by firewall
4. **Invalid recipient**: Check the email address is valid

**Solutions**:
- Check spam folder
- Wait a few minutes and try again
- Verify port 587 is open: `telnet smtp.gmail.com 587`
- Check Flask logs for SMTP errors

### Rate Limiting

Gmail enforces sending limits:
- **500 emails/day** for free Gmail accounts
- **2,000 emails/day** for Google Workspace accounts

If you exceed these limits, Gmail will temporarily block sending.

## Alternative SMTP Providers

If you prefer not to use Gmail, Key-Bridge supports any SMTP provider:

### SendGrid

```env
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USERNAME=apikey
SMTP_PASSWORD=your-sendgrid-api-key
SMTP_USE_TLS=true
```

### Amazon SES

```env
SMTP_HOST=email-smtp.us-east-1.amazonaws.com
SMTP_PORT=587
SMTP_USERNAME=your-ses-smtp-username
SMTP_PASSWORD=your-ses-smtp-password
SMTP_USE_TLS=true
```

### Mailgun

```env
SMTP_HOST=smtp.mailgun.org
SMTP_PORT=587
SMTP_USERNAME=postmaster@your-domain.mailgun.org
SMTP_PASSWORD=your-mailgun-password
SMTP_USE_TLS=true
```

## Security Best Practices

1. **Never commit App Passwords to Git**
   - Add `.env` to `.gitignore`
   - Use `.env.example` as a template

2. **Rotate App Passwords regularly**
   - Generate new App Passwords every 6 months
   - Revoke old App Passwords

3. **Use environment variables**
   - Don't hardcode credentials in code
   - Use `.env` for local development
   - Use secure secret management in production

4. **Limit App Password access**
   - Create separate App Passwords for each application
   - Revoke immediately if compromised

5. **Monitor email sending**
   - Check logs for unusual activity
   - Set up alerts for high email volumes

## Production Recommendations

For production deployments:

1. **Use dedicated email service**
   - Gmail is suitable for development/testing
   - Use SendGrid, AWS SES, or Mailgun for production
   - Better deliverability and higher sending limits

2. **Configure SPF, DKIM, DMARC**
   - Improve email deliverability
   - Prevent spoofing and phishing

3. **Use a custom domain**
   - Emails from `@keybridge.com` instead of `@gmail.com`
   - More professional appearance

4. **Implement email queuing**
   - Use background workers (Celery, RQ)
   - Retry failed emails automatically

5. **Monitor email metrics**
   - Track delivery rates
   - Monitor bounce and complaint rates
   - Set up alerts for failures

## Additional Resources

- [Gmail App Passwords Documentation](https://support.google.com/accounts/answer/185833)
- [Google 2-Step Verification](https://www.google.com/landing/2step/)
- [SMTP Authentication](https://developers.google.com/gmail/imap/xoauth2-protocol)
- [Email Best Practices](https://sendgrid.com/blog/email-best-practices/)

## Support

If you continue to have issues:
1. Check Flask logs for detailed error messages
2. Review this guide thoroughly
3. Try the troubleshooting steps
4. Open a [GitHub Issue](https://github.com/Surya-Hariharan/Key-Bridge/issues) with:
   - Error message (without sensitive data)
   - Configuration (without passwords)
   - Steps to reproduce

---

**Last Updated**: 2025  
**Maintained By**: Key-Bridge Development Team
