"""
Email service for OOB delivery and notifications
"""

import os
from datetime import datetime, timezone
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import aiosmtplib
import structlog

from ..config import settings

logger = structlog.get_logger(__name__)


class EmailService:
    """
    Email service for sending OOB keys and security notifications.
    
    Uses MailHog for development and can be configured for production SMTP.
    """
    
    def __init__(self):
        self.smtp_host = settings.mail_host
        self.smtp_port = settings.mail_port
        self.smtp_username = settings.mail_username
        self.smtp_password = settings.mail_password
        self.mail_from = settings.mail_from
    
    async def send_email(self, to_email: str, subject: str, body_text: str, body_html: Optional[str] = None):
        """
        Send email via SMTP.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body_text: Plain text body
            body_html: Optional HTML body
        """
        try:
            # Create message
            message = MIMEMultipart('alternative')
            message['Subject'] = subject
            message['From'] = self.mail_from
            message['To'] = to_email
            
            # Add text part
            text_part = MIMEText(body_text, 'plain')
            message.attach(text_part)
            
            # Add HTML part if provided
            if body_html:
                html_part = MIMEText(body_html, 'html')
                message.attach(html_part)
            
            # Connect and send
            smtp_kwargs = {
                'hostname': self.smtp_host,
                'port': self.smtp_port,
                'start_tls': False,  # MailHog doesn't use TLS
                'use_tls': False,
            }
            
            # Add auth if configured
            if self.smtp_username and self.smtp_password:
                smtp_kwargs['username'] = self.smtp_username
                smtp_kwargs['password'] = self.smtp_password
            
            await aiosmtplib.send(message, **smtp_kwargs)
            
            logger.info("Email sent successfully", 
                       to_email=to_email, 
                       subject=subject)
            
        except Exception as e:
            logger.error("Failed to send email", 
                        to_email=to_email, 
                        subject=subject, 
                        error=str(e))
            raise
    
    async def send_oob_email(self, 
                            recipient_email: str, 
                            session_id: str, 
                            half_oob: str,
                            document_name: Optional[str] = None,
                            expires_at: Optional[datetime] = None):
        """
        Send OOB email with the second half of the key.
        
        Args:
            recipient_email: Email address to send to
            session_id: Session UUID
            half_oob: The OOB half of the key (8 characters)
            document_name: Optional document name
            expires_at: Session expiry time
        """
        
        subject = "🔐 Secure File Access Key - Part 2"
        
        # Format expiry time
        expiry_str = "No expiry"
        if expires_at:
            expiry_str = expires_at.strftime("%Y-%m-%d %H:%M UTC")
        
        doc_info = f" for '{document_name}'" if document_name else ""
        
        body_text = f"""
You've received a secure file{doc_info}.

To access the file, you'll need both parts of the access key:

🔑 Your access key part: {half_oob}

To download the file:
1. Go to the secure portal
2. Enter the session ID: {session_id}
3. Enter BOTH key parts when prompted:
   - Part 1 (provided by sender)
   - Part 2 (this email): {half_oob}

⚠️  IMPORTANT SECURITY NOTES:
- This key part will expire on: {expiry_str}
- Do not share this key with anyone else
- Delete this email after use
- Both key parts are required - neither part alone can access the file

If you did not expect this email, please ignore it.

---
DH Research Security System
"""
        
        body_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .key-box {{ 
            background: #f8f9fa; 
            border: 2px solid #007bff; 
            border-radius: 8px; 
            padding: 15px; 
            margin: 20px 0; 
            text-align: center;
            font-family: monospace;
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
        }}
        .warning {{ 
            background: #fff3cd; 
            border: 1px solid #ffeaa7; 
            border-radius: 4px; 
            padding: 15px; 
            margin: 20px 0; 
        }}
        .session-id {{ 
            font-family: monospace; 
            background: #f1f3f4; 
            padding: 4px 8px; 
            border-radius: 4px; 
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔐 Secure File Access Key - Part 2</h1>
        
        <p>You've received a secure file{doc_info}.</p>
        
        <p>To access the file, you'll need both parts of the access key:</p>
        
        <div class="key-box">
            🔑 Your access key part: {half_oob}
        </div>
        
        <h3>To download the file:</h3>
        <ol>
            <li>Go to the secure portal</li>
            <li>Enter the session ID: <span class="session-id">{session_id}</span></li>
            <li>Enter BOTH key parts when prompted:
                <ul>
                    <li>Part 1 (provided by sender)</li>
                    <li>Part 2 (this email): <strong>{half_oob}</strong></li>
                </ul>
            </li>
        </ol>
        
        <div class="warning">
            <h4>⚠️ IMPORTANT SECURITY NOTES:</h4>
            <ul>
                <li>This key part will expire on: <strong>{expiry_str}</strong></li>
                <li>Do not share this key with anyone else</li>
                <li>Delete this email after use</li>
                <li>Both key parts are required - neither part alone can access the file</li>
            </ul>
        </div>
        
        <p><em>If you did not expect this email, please ignore it.</em></p>
        
        <hr>
        <small>DH Research Security System</small>
    </div>
</body>
</html>
"""
        
        await self.send_email(recipient_email, subject, body_text, body_html)
    
    async def send_security_notification(self, 
                                       recipient_email: str,
                                       user_name: str,
                                       message: str,
                                       notification_type: str = "security_alert"):
        """
        Send security notification to user.
        
        Args:
            recipient_email: Email address
            user_name: User's display name
            message: Notification message
            notification_type: Type of notification
        """
        
        type_emoji = {
            "security_alert": "🚨",
            "session_suspended": "⚠️",
            "session_rekeyed": "🔄",
            "login_anomaly": "🔐"
        }.get(notification_type, "ℹ️")
        
        subject = f"{type_emoji} Security Notification - DH Research"
        
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        
        body_text = f"""
Hello {user_name},

We're writing to inform you of a security event on your account:

{message}

Time: {timestamp}
Event Type: {notification_type}

If this was not expected or if you have concerns about your account security, please contact support immediately.

Best regards,
DH Research Security Team
"""
        
        body_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .alert {{ 
            background: #fff3cd; 
            border-left: 4px solid #ffc107; 
            padding: 15px; 
            margin: 20px 0; 
        }}
        .timestamp {{ color: #666; font-size: 14px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{type_emoji} Security Notification</h1>
        
        <p>Hello {user_name},</p>
        
        <p>We're writing to inform you of a security event on your account:</p>
        
        <div class="alert">
            <strong>{message}</strong>
        </div>
        
        <p class="timestamp">
            <strong>Time:</strong> {timestamp}<br>
            <strong>Event Type:</strong> {notification_type}
        </p>
        
        <p>If this was not expected or if you have concerns about your account security, please contact support immediately.</p>
        
        <p>Best regards,<br>
        <strong>DH Research Security Team</strong></p>
    </div>
</body>
</html>
"""
        
        await self.send_email(recipient_email, subject, body_text, body_html)
    
    async def send_verification_email(self, recipient_email: str, user_name: str, verification_code: str):
        """
        Send email verification.
        
        Args:
            recipient_email: Email address
            user_name: User's display name
            verification_code: Verification code
        """
        
        subject = "Welcome to DH Research - Verify Your Email"
        
        body_text = f"""
Welcome to DH Research, {user_name}!

Please verify your email address by entering this code in the application:

Verification Code: {verification_code}

This code will expire in 24 hours.

If you didn't create an account, you can safely ignore this email.

Best regards,
DH Research Team
"""
        
        body_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .code-box {{ 
            background: #f8f9fa; 
            border: 2px solid #28a745; 
            border-radius: 8px; 
            padding: 20px; 
            margin: 20px 0; 
            text-align: center;
            font-family: monospace;
            font-size: 32px;
            font-weight: bold;
            color: #28a745;
            letter-spacing: 4px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Welcome to DH Research!</h1>
        
        <p>Hello {user_name},</p>
        
        <p>Please verify your email address by entering this code in the application:</p>
        
        <div class="code-box">
            {verification_code}
        </div>
        
        <p>This code will expire in 24 hours.</p>
        
        <p><em>If you didn't create an account, you can safely ignore this email.</em></p>
        
        <p>Best regards,<br>
        <strong>DH Research Team</strong></p>
    </div>
</body>
</html>
"""
        
        await self.send_email(recipient_email, subject, body_text, body_html)