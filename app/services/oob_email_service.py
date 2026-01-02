"""
Out-of-band email service for key fragment delivery
Sends client key halves via email using SMTP
"""

import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from typing import Optional, Dict
from pathlib import Path
import structlog

import os
import sys

# Handle imports for both module and direct execution
try:
    from ..database import db_manager
    from ..config.settings import settings
except ImportError:
    # Direct execution fallback
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from app.database import db_manager
    from app.config.settings import settings

logger = structlog.get_logger(__name__)


class OOBEmailService:
    """
    Out-of-band email delivery for key fragments.
    
    Sends client key halves via email to recipients.
    Keys are single-use and time-limited.
    """
    
    @staticmethod
    def load_smtp_config() -> Dict:
        """Load SMTP configuration from environment variables."""
        try:
            config = {
                'host': os.getenv('SMTP_HOST', 'localhost'),
                'port': int(os.getenv('SMTP_PORT', '1025')),
                'use_tls': os.getenv('SMTP_USE_TLS', 'false').lower() == 'true',
                'username': os.getenv('SMTP_USERNAME', ''),
                'password': os.getenv('SMTP_PASSWORD', ''),
                'from_email': os.getenv('SMTP_FROM_EMAIL', 'noreply@keybridge.local'),
                'from_name': os.getenv('SMTP_FROM_NAME', 'Key-Bridge')
            }
            
            logger.info(
                "SMTP config loaded from environment",
                host=config['host'],
                port=config['port'],
                use_tls=config['use_tls']
            )
            return config
            
        except Exception as e:
            logger.error("Failed to load SMTP config", error=str(e))
            return {
                'host': 'localhost',
                'port': 1025,
                'use_tls': False,
                'username': '',
                'password': '',
                'from_email': 'noreply@keybridge.local',
                'from_name': 'Key-Bridge'
            }
    
    @staticmethod
    def send_key_fragment_email(
        session_id: str,
        recipient_email: str,
        client_half_encoded: str,
        sender_name: str = None,
        expires_at: datetime = None
    ) -> bool:
        """
        Send client key half via email.
        
        Args:
            session_id: Session UUID
            recipient_email: Recipient email address
            client_half_encoded: Base64url-encoded client key half
            sender_name: Name of sender (optional)
            expires_at: Key expiry datetime
            
        Returns:
            bool: True if email sent successfully
        """
        try:
            smtp_config = OOBEmailService.load_smtp_config()
            
            if not smtp_config:
                logger.error("Cannot send email - SMTP config missing")
                return False
            
            # Create email message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = 'Key-Bridge: Secure File Access Key'
            msg['From'] = f"{smtp_config.get('from_name', 'Key-Bridge')} <{smtp_config.get('from_email')}>"
            msg['To'] = recipient_email
            
            # Calculate expiry time
            if expires_at:
                expiry_str = expires_at.strftime('%Y-%m-%d %H:%M UTC')
                hours_left = int((expires_at - datetime.now(timezone.utc)).total_seconds() / 3600)
            else:
                expiry_str = '24 hours'
                hours_left = 24
            
            # Create email body
            text_body = f"""
Key-Bridge Secure File Transfer

You have received a secure file from {sender_name or 'a user'}.

To access the file, you need this access key:

{client_half_encoded}

IMPORTANT:
- This key is valid for {hours_left} hours (expires: {expiry_str})
- The key can only be used once
- Keep this key secure - do not share it
- You will need to provide this key when accessing the file

Session ID: {session_id}

To access your file, visit the Key-Bridge portal and provide both:
1. Your session credentials
2. This access key

---
Key-Bridge Secure File Transfer System
This is an automated message. Please do not reply.
            """.strip()
            
            html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #2c3e50; color: white; padding: 20px; text-align: center; }}
        .content {{ background: #f9f9f9; padding: 20px; border: 1px solid #ddd; }}
        .key-box {{ background: #fff; border: 2px solid #3498db; padding: 15px; margin: 20px 0; font-family: monospace; font-size: 14px; word-break: break-all; }}
        .warning {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 12px; margin: 15px 0; }}
        .footer {{ text-align: center; padding: 20px; color: #777; font-size: 12px; }}
        .btn {{ display: inline-block; background: #3498db; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; margin: 10px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔐 Key-Bridge</h1>
            <p>Secure File Transfer</p>
        </div>
        
        <div class="content">
            <h2>You've Received a Secure File</h2>
            <p>{'<strong>' + sender_name + '</strong>' if sender_name else 'A user'} has shared a file with you through Key-Bridge.</p>
            
            <p>To access the file, you need this <strong>access key</strong>:</p>
            
            <div class="key-box">
                {client_half_encoded}
            </div>
            
            <div class="warning">
                <strong>⚠️ Important Security Information:</strong>
                <ul>
                    <li>This key is valid for <strong>{hours_left} hours</strong> (expires: {expiry_str})</li>
                    <li>The key can only be used <strong>once</strong></li>
                    <li>Keep this key secure - <strong>do not share it</strong></li>
                    <li>You need this key along with your session credentials</li>
                </ul>
            </div>
            
            <p><strong>Session ID:</strong> <code>{session_id}</code></p>
            
            <p>To download your file:</p>
            <ol>
                <li>Visit the Key-Bridge portal</li>
                <li>Log in with your credentials</li>
                <li>Navigate to the session</li>
                <li>Provide this access key when prompted</li>
            </ol>
        </div>
        
        <div class="footer">
            <p>Key-Bridge Secure File Transfer System</p>
            <p>This is an automated message. Please do not reply.</p>
        </div>
    </div>
</body>
</html>
            """.strip()
            
            # Attach both plain text and HTML versions
            msg.attach(MIMEText(text_body, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))
            
            # Send email
            with smtplib.SMTP(smtp_config.get('host'), smtp_config.get('port', 587)) as server:
                if smtp_config.get('use_tls', True):
                    server.starttls()
                
                if smtp_config.get('username') and smtp_config.get('password'):
                    server.login(smtp_config['username'], smtp_config['password'])
                
                server.send_message(msg)
            
            # Update database - mark OOB as sent
            with db_manager.get_cursor() as cursor:
                # Mark key fragment as sent
                cursor.execute(
                    """
                    UPDATE key_fragments
                    SET oob_sent = TRUE,
                        oob_sent_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
            
            logger.info(
                "OOB email sent successfully",
                session_id=session_id,
                recipient=recipient_email
            )
            
            return True
            
        except Exception as e:
            logger.error("Failed to send OOB email", error=str(e), session_id=session_id)
            return False
    
    @staticmethod
    def retry_failed_deliveries(max_attempts: int = 3) -> int:
        """
        Retry failed OOB email deliveries.
        
        Args:
            max_attempts: Maximum retry attempts
            
        Returns:
            int: Number of emails retried
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Get unsent key fragments that haven't expired
                cursor.execute(
                    """
                    SELECT 
                        kf.session_id, s.receiver_email,
                        kf.expires_at, s.sender_id
                    FROM key_fragments kf
                    JOIN sessions s ON kf.session_id = s.session_id
                    WHERE kf.oob_sent = FALSE
                    AND kf.expires_at > NOW()
                    LIMIT 10
                    """
                )
                
                failed_deliveries = cursor.fetchall()
                
                retried = 0
                for delivery in failed_deliveries:
                    # Log that manual intervention needed (cannot re-send without client_half)
                    logger.warning(
                        "Unsent OOB requires manual intervention",
                        session_id=delivery['session_id']
                    )
                    retried += 1
                
                return retried
                
        except Exception as e:
            logger.error("Failed to retry deliveries", error=str(e))
            return 0
    
    @staticmethod
    def mark_oob_accessed(session_id: str) -> bool:
        """
        Mark OOB delivery as accessed by recipient.
        
        Args:
            session_id: Session UUID
            
        Returns:
            bool: True if marked
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE key_fragments
                    SET oob_accessed = TRUE,
                        oob_accessed_at = %s
                    WHERE session_id = %s
                    AND oob_accessed = FALSE
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
                
                logger.info("OOB delivery marked as accessed", session_id=session_id)
                return True
                
        except Exception as e:
            logger.error("Failed to mark OOB accessed", error=str(e))
            return False
