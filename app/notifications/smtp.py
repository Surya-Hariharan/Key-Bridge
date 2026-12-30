"""
Email notification worker
Sends formatted emails for session invites with countdown timer
"""

import smtplib
import ssl

from app.settings import settings
from html import escape
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)

# Create a thread pool for background email sending
# Using 5 worker threads to handle concurrent email sending

def load_smtp_config():
    return {
        "host": settings.SMTP_HOST,
        "port": settings.SMTP_PORT,
        "use_tls": settings.SMTP_USE_TLS,
        "username": settings.SMTP_USER,
        "password": settings.SMTP_PASS,
        "from_email": settings.SMTP_FROM_EMAIL,
        "from_name": settings.SMTP_FROM_NAME,
        "timeout": settings.SMTP_TIMEOUT,
    }


def send_message(message, config):
    with smtplib.SMTP(config["host"], config["port"], timeout=config["timeout"]) as server:
        if config["use_tls"]:
            server.starttls(context=ssl.create_default_context())
        if config["username"]:
            server.login(config["username"], config["password"])
        server.send_message(message)


def send_password_reset_email(email, code):
    config = load_smtp_config()
    message = MIMEText(f"Your Key-Bridge password reset code is {code}. It expires in 10 minutes.")
    message["Subject"] = "Key-Bridge password reset"
    message["From"] = config["from_email"]
    message["To"] = email
    send_message(message, config)


def generate_session_invite_html(
    receiver_email: str,
    sender_email: str,
    session_id: str,
    key_share: str,
    message: str,
    expires_at: str,
    file_count: int
):
    """
    Generate beautiful HTML email with countdown timer.

    Args:
        receiver_email: Receiver's email address
        sender_email: Sender's email address
        session_id: Unique session ID
        key_share: One-time delivery of the transfer invitation code
        message: Message from sender
        expires_at: ISO format expiry timestamp
        file_count: Number of files shared

    Returns:
        HTML email content
    """
    # Parse expiry timestamp
    expiry_js = expires_at  # ISO format works directly in JavaScript

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Secure File Transfer - Key-Bridge</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            margin: 0;
            padding: 40px 20px;
        }}
        .container {{
            max-width: 600px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
            font-weight: 700;
        }}
        .header p {{
            margin: 10px 0 0 0;
            font-size: 16px;
            opacity: 0.9;
        }}
        .content {{
            padding: 40px 30px;
        }}
        .info-box {{
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
        }}
        .info-box h3 {{
            margin: 0 0 10px 0;
            color: #667eea;
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .info-box p {{
            margin: 5px 0;
            font-size: 16px;
            color: #333;
        }}
        .key-box {{
            background: #1a1a2e;
            color: #fff;
            padding: 20px;
            border-radius: 12px;
            font-family: 'Courier New', monospace;
            word-break: break-all;
            margin: 20px 0;
        }}
        .key-box h3 {{
            margin: 0 0 10px 0;
            color: #667eea;
            font-size: 14px;
        }}
        .key-value {{
            background: #0f0f1e;
            padding: 15px;
            border-radius: 8px;
            font-size: 14px;
            letter-spacing: 1px;
        }}
        .countdown {{
            text-align: center;
            margin: 30px 0;
            padding: 30px;
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            border-radius: 12px;
            color: white;
        }}
        .countdown h3 {{
            margin: 0 0 15px 0;
            font-size: 18px;
        }}
        .timer {{
            font-size: 36px;
            font-weight: 700;
            font-family: 'Courier New', monospace;
            letter-spacing: 2px;
        }}
        .message-box {{
            background: #fff4e6;
            border: 2px solid #ffa726;
            padding: 20px;
            border-radius: 12px;
            margin: 20px 0;
        }}
        .message-box h3 {{
            margin: 0 0 10px 0;
            color: #f57c00;
        }}
        .message-box p {{
            margin: 0;
            color: #333;
            line-height: 1.6;
        }}
        .cta-button {{
            display: inline-block;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 16px 40px;
            text-decoration: none;
            border-radius: 50px;
            font-weight: 600;
            font-size: 16px;
            margin: 20px 0;
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
            transition: transform 0.2s;
        }}
        .cta-button:hover {{
            transform: translateY(-2px);
        }}
        .footer {{
            text-align: center;
            padding: 30px;
            background: #f8f9fa;
            color: #666;
            font-size: 14px;
        }}
        .warning {{
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin: 20px 0;
            border-radius: 8px;
        }}
        .warning strong {{
            color: #f57c00;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔐 Secure File Transfer</h1>
            <p>You've received files from <strong>{escape(sender_email)}</strong></p>
        </div>

        <div class="content">
            <div class="info-box">
                <h3>📦 Transfer Details</h3>
                <p><strong>From:</strong> {escape(sender_email)}</p>
                <p><strong>To:</strong> {escape(receiver_email)}</p>
                <p><strong>Files:</strong> {file_count} file(s)</p>
            </div>

            {f'''
            <div class="message-box">
                <h3>💬 Message from Sender</h3>
                <p>{escape(message)}</p>
            </div>
            ''' if message else ''}

            <div class="key-box">
                <h3>🔑 Session ID</h3>
                <div class="key-value">{session_id}</div>
            </div>

            <div class="key-box">
                <h3>🔐 Invitation code</h3>
                <div class="key-value">{key_share}</div>
            </div>

            <div class="countdown">
                <h3>⏰ Time Remaining</h3>
                <div class="timer" id="countdown">Calculating...</div>
            </div>

            <div style="text-align: center;">
                <a href="{escape(settings.FRONTEND_URL.rstrip('/'), quote=True)}/sessions" class="cta-button">
                    Access Files Now
                </a>
            </div>

            <div class="warning">
                <strong>⚠️ Security Notice:</strong> This link expires soon. Copy both the Session ID and Access Key to join the secure session. Never share these credentials with anyone except through secure channels.
            </div>
        </div>

        <div class="footer">
            <p>This is an automated message from Key-Bridge Secure File Transfer.</p>
            <p>If you did not expect this email, please ignore it.</p>
            <p>&copy; 2024 Key-Bridge. All rights reserved.</p>
        </div>
    </div>

    <script>
        // Real-time countdown timer
        function updateCountdown() {{
            const expiresAt = new Date("{expiry_js}").getTime();
            const now = new Date().getTime();
            const distance = expiresAt - now;

            if (distance < 0) {{
                document.getElementById("countdown").innerHTML = "EXPIRED";
                document.getElementById("countdown").style.color = "#ff4444";
                return;
            }}

            const hours = Math.floor(distance / (1000 * 60 * 60));
            const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
            const seconds = Math.floor((distance % (1000 * 60)) / 1000);

            document.getElementById("countdown").innerHTML =
                String(hours).padStart(2, '0') + ":" +
                String(minutes).padStart(2, '0') + ":" +
                String(seconds).padStart(2, '0');
        }}

        // Update every second
        updateCountdown();
        setInterval(updateCountdown, 1000);
    </script>
</body>
</html>
    """
    return html


def send_session_invite_email(
    receiver_email: str,
    sender_email: str,
    session_id: str,
    key_share: str,
    message: str,
    expires_at: str,
    file_count: int
):
    """
    Send session invite email to receiver.

    Args:
        receiver_email: Receiver's email address
        sender_email: Sender's email address
        session_id: Unique session ID
        key_share: One-time delivery of the transfer invitation code
        message: Message from sender
        expires_at: ISO format expiry timestamp
        file_count: Number of files
    """
    try:
        config = load_smtp_config()

        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'🔐 Secure Files from {sender_email} - Key-Bridge'
        msg['From'] = f"{config['from_name']} <{config['from_email']}>"
        msg['To'] = receiver_email

        # Generate HTML content
        html_content = generate_session_invite_html(
            receiver_email=receiver_email,
            sender_email=sender_email,
            session_id=session_id,
            key_share=key_share,
            message=message,
            expires_at=expires_at,
            file_count=file_count
        )

        # Plain text fallback
        text_content = f"""
Secure File Transfer - Key-Bridge

You've received {file_count} file(s) from {sender_email}.

Session ID: {session_id}
Invitation code: {key_share}

{f'Message: {message}' if message else ''}

This session expires at: {expires_at}

Visit {settings.FRONTEND_URL.rstrip('/')}/sessions to access your files.

Never share these credentials with anyone.

---
Key-Bridge Secure File Transfer
        """

        # Attach parts
        msg.attach(MIMEText(text_content, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))

        # Send on a dedicated SMTP connection
        send_message(msg, config)

        logger.info(
            "Session invite email sent successfully",
            session_id=session_id
        )
        return True

    except Exception as e:
        logger.error(
            "Failed to send session invite email",
            error_type=type(e).__name__,
            session_id=session_id
        )
        raise


def generate_otp_email_html(email: str, otp_code: str, expiry_minutes: int = 10):
    """
    Generate beautiful HTML email for OTP verification.

    Args:
        email: Recipient email address
        otp_code: 6-digit OTP code
        expiry_minutes: OTP validity period in minutes

    Returns:
        HTML email content
    """
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Email Verification - Key-Bridge</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            margin: 0;
            padding: 40px 20px;
        }}
        .container {{
            max-width: 600px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
            font-weight: 700;
        }}
        .header p {{
            margin: 10px 0 0 0;
            font-size: 16px;
            opacity: 0.9;
        }}
        .content {{
            padding: 40px 30px;
        }}
        .otp-box {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 15px;
            text-align: center;
            margin: 30px 0;
        }}
        .otp-code {{
            font-size: 48px;
            font-weight: 700;
            letter-spacing: 8px;
            margin: 20px 0;
            font-family: 'Courier New', monospace;
        }}
        .warning {{
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
        }}
        .warning p {{
            margin: 0;
            color: #856404;
            font-size: 14px;
        }}
        .footer {{
            background: #f8f9fa;
            padding: 30px;
            text-align: center;
            color: #6c757d;
            font-size: 14px;
        }}
        .button {{
            display: inline-block;
            padding: 15px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            text-decoration: none;
            border-radius: 10px;
            font-weight: 600;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔐 Email Verification</h1>
            <p>Key-Bridge Secure Platform</p>
        </div>

        <div class="content">
            <h2 style="color: #333; margin-top: 0;">Welcome to Key-Bridge!</h2>
            <p style="color: #666; font-size: 16px; line-height: 1.6;">
                Thank you for registering with Key-Bridge. To complete your account setup and ensure the security
                of your account, please verify your email address using the One-Time Password (OTP) below.
            </p>

            <div class="otp-box">
                <p style="margin: 0; font-size: 16px; opacity: 0.9;">Your Verification Code</p>
                <div class="otp-code">{otp_code}</div>
                <p style="margin: 0; font-size: 14px; opacity: 0.8;">
                    Valid for {expiry_minutes} minutes
                </p>
            </div>

            <p style="color: #666; font-size: 16px; line-height: 1.6;">
                Enter this code on the registration page to activate your account. Once verified, you'll be able
                to log in and start using Key-Bridge's secure file transfer features.
            </p>

            <div class="warning">
                <p><strong>⚠️ Security Notice:</strong></p>
                <p>• Never share this code with anyone</p>
                <p>• Key-Bridge staff will never ask for your OTP</p>
                <p>• If you didn't request this code, please ignore this email</p>
            </div>
        </div>

        <div class="footer">
            <p style="margin: 0 0 10px 0;">
                <strong>Key-Bridge</strong> - Email-Invited File Transfer
            </p>
            <p style="margin: 0; font-size: 12px;">
                This is an automated message. Please do not reply to this email.
            </p>
        </div>
    </div>
</body>
</html>
    """
    return html


def send_otp_email(email: str, otp_code: str, expiry_minutes: int = 10):
    """
    Send OTP verification email (synchronous version with optimizations).
    Enhanced with immediate sending, retry logic, and better error messages.

    Args:
        email: Recipient email address
        otp_code: 6-digit OTP code
        expiry_minutes: OTP validity period in minutes

    Returns:
        bool: True if email sent successfully

    Raises:
        Exception: If email sending fails with detailed error message
    """
    try:
        logger.info(f"Attempting to send OTP email to {email}")
        config = load_smtp_config()

        # Validate email before attempting to send
        if not email or '@' not in email:
            raise ValueError(f"Invalid email address: {email}")

        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = 'Verify your email - Key-Bridge'
        msg['From'] = f"{config.get('from_name', 'Key-Bridge')} <{config.get('from_email', 'noreply@keybridge.com')}>"
        msg['To'] = email
        msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')

        # Generate HTML content
        html_content = generate_otp_email_html(email, otp_code, expiry_minutes)

        # Plain text fallback
        text_content = f"""
Key-Bridge Email Verification

Your verification code is: {otp_code}

This code will expire in {expiry_minutes} minutes.

Enter this code on the registration page to complete your account setup.

SECURITY WARNING:
- Never share this code with anyone
- Key-Bridge staff will never ask for your OTP
- If you didn't request this code, please ignore this email

---
Key-Bridge Secure Platform
        """

        # Attach parts
        msg.attach(MIMEText(text_content, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))

        # Send email using connection pool with retry logic
        max_send_retries = 2
        for send_attempt in range(max_send_retries):
            try:
                send_message(msg, config)
                logger.info("Registration email delivered")
                return True
            except (OSError, smtplib.SMTPException):
                if send_attempt == max_send_retries - 1:
                    raise
                time.sleep(0.5)

    except Exception as e:
        logger.error("Registration email delivery failed", error_type=type(e).__name__)
        raise
