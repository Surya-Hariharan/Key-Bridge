"""
Enhanced Email Worker with DB Polling & MailHog SMTP

Features:
- Polls oob_tokens table for status='pending', delivered=False
- Sends HTML email with OOB link
- Retries with exponential backoff
- Updates delivered status
- Audit logging
"""

import os
import time
import smtplib
import json
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..storage.models import OOBToken, DHSession
from ..utils.audit import append_audit

# Load SMTP config
SMTP_CONFIG_PATH = os.getenv('SMTP_CONFIG_PATH', './config/smtp.json')
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://keybridge_user:secure_password@localhost:5432/keybridge_db')
POLL_INTERVAL = int(os.getenv('EMAIL_POLL_INTERVAL', 10))  # seconds
MAX_RETRIES = int(os.getenv('EMAIL_MAX_RETRIES', 3))
BASE_URL = os.getenv('BASE_URL', 'http://localhost:5173')

# Database setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def load_smtp_config():
    """Load SMTP configuration from JSON file"""
    try:
        with open(SMTP_CONFIG_PATH, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        # Default MailHog config
        return {
            "host": "localhost",
            "port": 1025,
            "username": "",
            "password": "",
            "from_email": "noreply@keybridge.local",
            "from_name": "KeyBridge Secure Exchange"
        }


def generate_email_html(recipient_email: str, link_code: str, session_id: str, expires_at: datetime) -> str:
    """Generate HTML email template"""
    oob_link = f"{BASE_URL}/oob/join?code={link_code}"
    expiry_str = expires_at.strftime('%B %d, %Y at %I:%M %p UTC')
    
    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Secure File Delivery - KeyBridge</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="color: white; margin: 0; font-size: 28px;">🔐 KeyBridge</h1>
        <p style="color: #f0f0f0; margin: 10px 0 0 0; font-size: 14px;">Secure File Exchange</p>
    </div>
    
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e0e0e0; border-top: none;">
        <h2 style="color: #667eea; margin-top: 0;">You've Received a Secure File</h2>
        
        <p>Hello <strong>{recipient_email}</strong>,</p>
        
        <p>Someone has sent you an encrypted file using KeyBridge's secure exchange platform. To access your file, click the button below:</p>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{oob_link}" 
               style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                      color: white; 
                      padding: 15px 40px; 
                      text-decoration: none; 
                      border-radius: 5px; 
                      display: inline-block; 
                      font-weight: bold;
                      font-size: 16px;">
                Access Your Secure File
            </a>
        </div>
        
        <div style="background: #fff; border-left: 4px solid #667eea; padding: 15px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px;"><strong>⏰ Important:</strong></p>
            <p style="margin: 5px 0 0 0; font-size: 14px;">This link expires on <strong>{expiry_str}</strong> and can only be used once.</p>
        </div>
        
        <div style="background: #fff3cd; border: 1px solid #ffc107; padding: 15px; margin: 20px 0; border-radius: 5px;">
            <p style="margin: 0; font-size: 13px; color: #856404;">
                <strong>🔒 Security Notice:</strong><br>
                This file is encrypted end-to-end using Diffie-Hellman key exchange. 
                The decryption key is split between you and the sender for maximum security.
            </p>
        </div>
        
        <p style="font-size: 12px; color: #666; margin-top: 30px;">
            <strong>Session ID:</strong> {session_id[:8]}...<br>
            <strong>Delivered:</strong> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}
        </p>
        
        <hr style="border: none; border-top: 1px solid #e0e0e0; margin: 30px 0;">
        
        <p style="font-size: 11px; color: #999; text-align: center;">
            If you did not expect this email, you can safely ignore it.<br>
            This is an automated message from KeyBridge. Please do not reply.
        </p>
    </div>
    
    <div style="text-align: center; margin-top: 20px; font-size: 11px; color: #999;">
        <p>Powered by <strong>KeyBridge</strong> - Enhanced DH Key Exchange</p>
    </div>
</body>
</html>
"""


def generate_email_plaintext(recipient_email: str, link_code: str, session_id: str, expires_at: datetime) -> str:
    """Generate plaintext email fallback"""
    oob_link = f"{BASE_URL}/oob/join?code={link_code}"
    expiry_str = expires_at.strftime('%B %d, %Y at %I:%M %p UTC')
    
    return f"""
KeyBridge Secure File Exchange
================================

Hello {recipient_email},

You've received an encrypted file through KeyBridge's secure exchange platform.

To access your file, visit this link:
{oob_link}

IMPORTANT:
- This link expires on {expiry_str}
- It can only be used once
- The file is encrypted end-to-end using Diffie-Hellman key exchange

Session ID: {session_id[:8]}...
Delivered: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}

---
If you did not expect this email, you can safely ignore it.
This is an automated message from KeyBridge.
"""


def send_email(recipient_email: str, subject: str, html_body: str, text_body: str, smtp_config: dict) -> bool:
    """Send email via SMTP"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{smtp_config['from_name']} <{smtp_config['from_email']}>"
        msg['To'] = recipient_email
        
        # Attach plaintext and HTML parts
        part1 = MIMEText(text_body, 'plain')
        part2 = MIMEText(html_body, 'html')
        msg.attach(part1)
        msg.attach(part2)
        
        # Connect to SMTP server
        server = smtplib.SMTP(smtp_config['host'], smtp_config['port'])
        
        # Login if credentials provided (not needed for MailHog)
        if smtp_config.get('username') and smtp_config.get('password'):
            server.starttls()
            server.login(smtp_config['username'], smtp_config['password'])
        
        # Send email
        server.send_message(msg)
        server.quit()
        
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send to {recipient_email}: {str(e)}")
        return False


def process_pending_tokens():
    """Poll database and process pending OOB tokens"""
    db = SessionLocal()
    smtp_config = load_smtp_config()
    
    try:
        # Query pending tokens
        pending_tokens = db.query(OOBToken).filter(
            OOBToken.status == 'pending',
            OOBToken.delivered == False,
            OOBToken.expiry_at > datetime.now(timezone.utc)
        ).all()
        
        for token in pending_tokens:
            print(f"[EMAIL WORKER] Processing token {token.id} for {token.recipient_email}")
            
            # Get session details
            session = db.query(DHSession).filter(DHSession.id == token.dh_session_id).first()
            if not session:
                print(f"[EMAIL ERROR] Session not found for token {token.id}")
                continue
            
            # Generate email content
            html_body = generate_email_html(
                token.recipient_email,
                token.link_code,
                str(session.id),
                token.expiry_at
            )
            
            text_body = generate_email_plaintext(
                token.recipient_email,
                token.link_code,
                str(session.id),
                token.expiry_at
            )
            
            subject = "🔐 Secure File Delivery - KeyBridge"
            
            # Attempt to send with retries
            retry_count = 0
            sent = False
            
            while retry_count < MAX_RETRIES and not sent:
                sent = send_email(token.recipient_email, subject, html_body, text_body, smtp_config)
                
                if not sent:
                    retry_count += 1
                    if retry_count < MAX_RETRIES:
                        wait_time = 2 ** retry_count  # Exponential backoff
                        print(f"[EMAIL RETRY] Attempt {retry_count}/{MAX_RETRIES}, waiting {wait_time}s...")
                        time.sleep(wait_time)
            
            if sent:
                # Update token status
                token.delivered = True
                token.delivered_at = datetime.now(timezone.utc)
                token.delivered_via = 'email'
                token.status = 'delivered'
                
                # Audit log
                append_audit(
                    db,
                    event_type='email_delivered',
                    actor='email_worker',
                    session_id=session.id,
                    metadata={'token_id': str(token.id), 'recipient': token.recipient_email}
                )
                
                db.commit()
                print(f"[EMAIL SUCCESS] Token {token.id} delivered to {token.recipient_email}")
            else:
                print(f"[EMAIL FAILED] Could not deliver token {token.id} after {MAX_RETRIES} attempts")
                # Optionally mark as failed or retry later
        
        return len(pending_tokens)
    
    except Exception as e:
        print(f"[EMAIL WORKER ERROR] {str(e)}")
        db.rollback()
        return 0
    finally:
        db.close()


def run_worker():
    """Main worker loop"""
    print(f"[EMAIL WORKER] Starting... polling every {POLL_INTERVAL}s")
    print(f"[EMAIL WORKER] Base URL: {BASE_URL}")
    print(f"[EMAIL WORKER] Database: {DATABASE_URL[:50]}...")
    
    smtp_config = load_smtp_config()
    print(f"[EMAIL WORKER] SMTP: {smtp_config['host']}:{smtp_config['port']}")
    
    while True:
        try:
            processed = process_pending_tokens()
            if processed > 0:
                print(f"[EMAIL WORKER] Processed {processed} token(s)")
        except Exception as e:
            print(f"[EMAIL WORKER CRITICAL] {str(e)}")
        
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run_worker()
