"""
Email notification worker
Sends formatted emails for session invites with countdown timer
"""

import smtplib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)

# Create a thread pool for background email sending
# Using 5 worker threads to handle concurrent email sending
EMAIL_EXECUTOR = ThreadPoolExecutor(max_workers=5, thread_name_prefix='email_worker')

# SMTP connection pool cache (thread-safe)
_smtp_config_cache = None
_smtp_connection_pool = {}
_config_lock = threading.Lock()
_pool_lock = threading.Lock()
_pool_max_age = 300  # 5 minutes max connection age


def get_smtp_connection(config):
    """
    Get or create an SMTP connection from the pool.
    Implements connection reuse and automatic cleanup of stale connections.
    Enhanced with better error handling and immediate connection validation.
    """
    global _smtp_connection_pool
    
    thread_id = threading.get_ident()
    current_time = datetime.now().timestamp()
    
    with _pool_lock:
        # Check if we have a valid connection for this thread
        if thread_id in _smtp_connection_pool:
            conn_data = _smtp_connection_pool[thread_id]
            age = current_time - conn_data['created_at']
            
            # Reuse connection if it's less than 5 minutes old
            if age < _pool_max_age:
                try:
                    # Test if connection is still alive with quick noop
                    conn_data['connection'].noop()
                    logger.debug(f"Reusing SMTP connection (age: {age:.1f}s)")
                    return conn_data['connection']
                except Exception as e:
                    logger.warning(f"Stale SMTP connection detected, creating new one: {e}")
                    # Connection is dead, remove it
                    try:
                        conn_data['connection'].quit()
                    except:
                        pass
                    del _smtp_connection_pool[thread_id]
        
        # Create new connection with retry logic
        logger.debug("Creating new SMTP connection")
        max_retries = 3
        retry_delay = 1  # seconds
        
        for attempt in range(max_retries):
            try:
                server = smtplib.SMTP(config['host'], config['port'], timeout=config.get('timeout', 10))
                server.set_debuglevel(0)  # Disable debug for performance
                
                if config.get('use_tls', True):
                    server.starttls()
                
                # Only login if credentials are provided
                if config.get('username') and config.get('password'):
                    server.login(config['username'], config['password'])
                    logger.debug("SMTP authentication successful")
                else:
                    logger.warning("No SMTP credentials provided - using unauthenticated connection")
                
                # Test connection immediately
                server.noop()
                
                # Store in pool
                _smtp_connection_pool[thread_id] = {
                    'connection': server,
                    'created_at': current_time
                }
                
                logger.info(f"SMTP connection established and cached (attempt {attempt + 1}/{max_retries})")
                return server
                
            except smtplib.SMTPAuthenticationError as e:
                logger.error(f"SMTP authentication failed: {e}")
                raise ValueError("SMTP authentication failed. Please check your email credentials.")
            except smtplib.SMTPConnectError as e:
                logger.error(f"SMTP connection failed: {e}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(retry_delay)
                    continue
                raise ValueError(f"Could not connect to SMTP server at {config['host']}:{config['port']}")
            except Exception as e:
                logger.error(f"Failed to create SMTP connection (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(retry_delay)
                    continue
                raise


def cleanup_smtp_pool():
    """Clean up old SMTP connections from the pool."""
    global _smtp_connection_pool
    
    current_time = datetime.now().timestamp()
    with _pool_lock:
        threads_to_remove = []
        for thread_id, conn_data in _smtp_connection_pool.items():
            age = current_time - conn_data['created_at']
            if age > _pool_max_age:
                try:
                    conn_data['connection'].quit()
                    logger.debug(f"Cleaned up old SMTP connection (age: {age:.1f}s)")
                except:
                    pass
                threads_to_remove.append(thread_id)
        
        for thread_id in threads_to_remove:
            del _smtp_connection_pool[thread_id]


def load_smtp_config():
    """
    Load SMTP configuration from environment variables or config/smtp.json (cached).
    Enhanced with better error messages and validation.
    """
    global _smtp_config_cache
    
    # Return cached config if available
    with _config_lock:
        if _smtp_config_cache is not None:
            logger.debug("Using cached SMTP configuration")
            return _smtp_config_cache
        
        # Try environment variables first (more secure)
        smtp_user = os.getenv("SMTP_USERNAME")
        smtp_pass = os.getenv("SMTP_PASSWORD")
        
        if smtp_user and smtp_pass:
            logger.info("✓ Using SMTP credentials from environment variables")
            _smtp_config_cache = {
                "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
                "port": int(os.getenv("SMTP_PORT", "587")),
                "use_tls": os.getenv("SMTP_USE_TLS", "true").lower() == "true",
                "username": smtp_user,
                "password": smtp_pass,
                "from_email": os.getenv("SMTP_FROM_EMAIL", "Key-Bridge <noreply@keybridge.com>"),
                "from_name": os.getenv("SMTP_FROM_NAME", "Key-Bridge Security"),
                "timeout": int(os.getenv("SMTP_TIMEOUT", "15"))  # Increased to 15 seconds
            }
            logger.info(f"SMTP Config: {_smtp_config_cache['host']}:{_smtp_config_cache['port']} (TLS: {_smtp_config_cache['use_tls']})")
            return _smtp_config_cache
        
        # Fallback to smtp.json
        config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'smtp.json')
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                
                # Validate required fields
                if not config.get('username') or not config.get('password'):
                    error_msg = """
                    ╔════════════════════════════════════════════════════════════╗
                    ║  SMTP CREDENTIALS NOT CONFIGURED                           ║
                    ╠════════════════════════════════════════════════════════════╣
                    ║  Email functionality requires SMTP credentials.            ║
                    ║                                                            ║
                    ║  Option 1: Environment Variables (Recommended)             ║
                    ║  --------------------------------------------------        ║
                    ║  Set the following environment variables:                  ║
                    ║    SMTP_USERNAME=your-email@gmail.com                      ║
                    ║    SMTP_PASSWORD=your-app-specific-password                ║
                    ║    SMTP_HOST=smtp.gmail.com                                ║
                    ║    SMTP_PORT=587                                           ║
                    ║                                                            ║
                    ║  Option 2: config/smtp.json                                ║
                    ║  --------------------------------------------------        ║
                    ║  Update config/smtp.json with:                             ║
                    ║    {                                                       ║
                    ║      "username": "your-email@gmail.com",                   ║
                    ║      "password": "your-app-specific-password"              ║
                    ║    }                                                       ║
                    ║                                                            ║
                    ║  For Gmail: Use App-Specific Password                      ║
                    ║  1. Enable 2FA on your Google Account                      ║
                    ║  2. Go to: https://myaccount.google.com/apppasswords      ║
                    ║  3. Generate a new app password                            ║
                    ║  4. Use that 16-character password                         ║
                    ╚════════════════════════════════════════════════════════════╝
                    """
                    logger.error(error_msg)
                    raise ValueError("SMTP credentials not configured. See logs for setup instructions.")
                
                # Add timeout if not present
                if 'timeout' not in config:
                    config['timeout'] = 15
                
                logger.info("✓ Using SMTP credentials from smtp.json")
                logger.warning("⚠ Consider using environment variables instead of smtp.json for better security")
                _smtp_config_cache = config
                return _smtp_config_cache
        except FileNotFoundError:
            error_msg = f"""
            ╔════════════════════════════════════════════════════════════╗
            ║  SMTP CONFIGURATION FILE NOT FOUND                         ║
            ╠════════════════════════════════════════════════════════════╣
            ║  File not found: {config_path}
            ║                                                            ║
            ║  Please set SMTP environment variables or create the      ║
            ║  smtp.json file with your email credentials.              ║
            ╚════════════════════════════════════════════════════════════╝
            """
            logger.error(error_msg)
            raise ValueError("SMTP configuration not found. Set SMTP_USERNAME and SMTP_PASSWORD environment variables.")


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
        key_share: Second half of encryption key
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
            <p>You've received files from <strong>{sender_email}</strong></p>
        </div>
        
        <div class="content">
            <div class="info-box">
                <h3>📦 Transfer Details</h3>
                <p><strong>From:</strong> {sender_email}</p>
                <p><strong>To:</strong> {receiver_email}</p>
                <p><strong>Files:</strong> {file_count} file(s)</p>
            </div>
            
            {f'''
            <div class="message-box">
                <h3>💬 Message from Sender</h3>
                <p>{message}</p>
            </div>
            ''' if message else ''}
            
            <div class="key-box">
                <h3>🔑 Session ID</h3>
                <div class="key-value">{session_id}</div>
            </div>
            
            <div class="key-box">
                <h3>🔐 Access Key (Keep this secure!)</h3>
                <div class="key-value">{key_share}</div>
            </div>
            
            <div class="countdown">
                <h3>⏰ Time Remaining</h3>
                <div class="timer" id="countdown">Calculating...</div>
            </div>
            
            <div style="text-align: center;">
                <a href="https://keybridge.local/sessions/join?session_id={session_id}" class="cta-button">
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
        key_share: Second half of encryption key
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
Access Key: {key_share}

{f'Message: {message}' if message else ''}

This session expires at: {expires_at}

Visit https://keybridge.local/sessions/join to access your files.

Never share these credentials with anyone.

---
Key-Bridge Secure File Transfer
        """
        
        # Attach parts
        msg.attach(MIMEText(text_content, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))
        
        # Send email using connection pool for better performance
        server = get_smtp_connection(config)
        server.send_message(msg)
        
        # Periodically clean up old connections
        cleanup_smtp_pool()
        
        logger.info(
            "Session invite email sent successfully",
            receiver_email=receiver_email,
            session_id=session_id
        )
        return True
        
    except Exception as e:
        logger.error(
            "Failed to send session invite email",
            error=str(e),
            receiver_email=receiver_email,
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
                <strong>Key-Bridge</strong> - End-to-End Encrypted File Transfer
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
        msg['Subject'] = f'Verify Your Email - OTP: {otp_code} - Key-Bridge'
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
                server = get_smtp_connection(config)
                server.send_message(msg)
                
                # Periodically clean up old connections
                cleanup_smtp_pool()
                
                logger.info(f"✓ OTP email sent successfully to {email} (code: {otp_code})")
                return True
                
            except Exception as send_error:
                logger.warning(f"Send attempt {send_attempt + 1}/{max_send_retries} failed: {send_error}")
                if send_attempt < max_send_retries - 1:
                    # Clear the connection pool to force reconnection
                    with _pool_lock:
                        thread_id = threading.get_ident()
                        if thread_id in _smtp_connection_pool:
                            try:
                                _smtp_connection_pool[thread_id]['connection'].quit()
                            except:
                                pass
                            del _smtp_connection_pool[thread_id]
                    import time
                    time.sleep(0.5)
                    continue
                raise
        
    except ValueError as e:
        # Configuration or validation errors
        logger.error(f"OTP email validation error: {e}", email=email)
        raise
    except Exception as e:
        logger.error(f"✗ Failed to send OTP email: {e}", email=email, exc_info=True)
        raise Exception(f"Email sending failed: {str(e)}. Please check SMTP configuration.")


def send_otp_email_async(email: str, otp_code: str, expiry_minutes: int = 10, callback=None):
    """
    Send OTP verification email asynchronously in background thread.
    Returns immediately without blocking.
    
    Args:
        email: Recipient email address
        otp_code: 6-digit OTP code
        expiry_minutes: OTP validity period in minutes
        callback: Optional callback function to call when done (receives success: bool, error: str)
        
    Returns:
        Future: A future object representing the background task
    """
    def _send_with_callback():
        try:
            result = send_otp_email(email, otp_code, expiry_minutes)
            if callback:
                callback(success=True, error=None)
            return result
        except Exception as e:
            if callback:
                callback(success=False, error=str(e))
            raise
    
    # Submit to thread pool executor
    future = EMAIL_EXECUTOR.submit(_send_with_callback)
    logger.info("OTP email queued for async sending", email=email)
    return future


def generate_dh_public_key_email_html(receiver_email: str, session_id: str, public_key_b64: str, sender_email: str = None):
    """
    Generate HTML for DH public key email.
    Sends the sender's DH public key securely via email.
    """
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Secure Key Exchange - Key-Bridge</title>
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
            text-transform: uppercase;
        }}
        .key-value {{
            background: #0f0f1e;
            padding: 15px;
            border-radius: 8px;
            font-size: 12px;
            letter-spacing: 1px;
            line-height: 1.6;
        }}
        .warning {{
            background: #fff4e6;
            border: 2px solid #ffa726;
            padding: 20px;
            border-radius: 12px;
            margin: 20px 0;
        }}
        .warning h3 {{
            margin: 0 0 10px 0;
            color: #f57c00;
        }}
        .warning p {{
            margin: 8px 0;
            color: #333;
            line-height: 1.6;
        }}
        .security-badge {{
            background: linear-gradient(135deg, #4ade80 0%, #22c55e 100%);
            color: white;
            padding: 12px 20px;
            border-radius: 50px;
            text-align: center;
            font-weight: 600;
            margin: 20px 0;
            box-shadow: 0 10px 30px rgba(34, 197, 94, 0.3);
        }}
        .footer {{
            text-align: center;
            padding: 30px;
            background: #f8f9fa;
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔐 Secure Key Exchange</h1>
            <p>Diffie-Hellman Public Key Received</p>
        </div>
        
        <div class="content">
            <div class="security-badge">
                ✅ Secure Email Delivery - MITM Protected
            </div>
            
            <p style="color: #333; font-size: 16px; line-height: 1.6;">
                Hello <strong>{receiver_email}</strong>,
            </p>
            
            <p style="color: #333; font-size: 16px; line-height: 1.6;">
                {'<strong>' + sender_email + '</strong>' if sender_email else 'A sender'} has initiated a secure 
                file transfer session with you. The sender's public key has been delivered securely via this email 
                to protect against Man-in-the-Middle (MITM) attacks.
            </p>
            
            <div class="info-box">
                <h3>📋 Session Information</h3>
                <p><strong>Session ID:</strong> {session_id}</p>
                <p><strong>Delivery Method:</strong> Secure Email (MITM-Resistant)</p>
                <p><strong>Encryption:</strong> X25519 Diffie-Hellman Key Exchange</p>
            </div>
            
            <div class="key-box">
                <h3>🔑 Sender's Public Key</h3>
                <div class="key-value">{public_key_b64}</div>
            </div>
            
            <p style="color: #333; font-size: 16px; line-height: 1.6;">
                <strong>What to do next:</strong>
            </p>
            <ol style="color: #333; font-size: 16px; line-height: 1.8;">
                <li>Log in to your Key-Bridge account</li>
                <li>Navigate to the session using Session ID: <code style="background: #f0f0f0; padding: 2px 8px; border-radius: 4px;">{session_id}</code></li>
                <li>The public key above will be automatically used for secure encryption</li>
                <li>Exchange your public key to complete the handshake</li>
            </ol>
            
            <div class="warning">
                <h3>🛡️ Security Information</h3>
                <p><strong>Why email delivery is more secure:</strong></p>
                <p>• Sending the public key via email adds an extra layer of security</p>
                <p>• MITM attackers cannot intercept both the application channel AND your email</p>
                <p>• This method significantly reduces the risk of key substitution attacks</p>
                <p>• Always verify the Session ID matches what you expect</p>
            </div>
            
            <p style="color: #666; font-size: 14px; line-height: 1.6; margin-top: 30px;">
                <strong>Note:</strong> This email contains cryptographic material for secure key exchange. 
                Do not forward this email or share the public key with unauthorized parties.
            </p>
        </div>
        
        <div class="footer">
            <p style="margin: 0 0 10px 0;">
                <strong>Key-Bridge</strong> - End-to-End Encrypted File Transfer
            </p>
            <p style="margin: 0; font-size: 12px;">
                This is an automated security notification. Please do not reply to this email.
            </p>
        </div>
    </div>
</body>
</html>
    """
    return html


def send_dh_public_key_email(receiver_email: str, session_id: str, public_key_b64: str, sender_email: str = None):
    """
    Send DH public key via email for secure key exchange.
    
    Args:
        receiver_email: Recipient email address
        session_id: Session ID
        public_key_b64: Base64-encoded public key
        sender_email: Sender's email (optional)
        
    Returns:
        bool: True if email sent successfully
    """
    try:
        config = load_smtp_config()
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'🔐 Secure Key Exchange - Session {session_id[:8]} - Key-Bridge'
        msg['From'] = f"{config['from_name']} <{config['from_email']}>"
        msg['To'] = receiver_email
        
        # Generate HTML content
        html_content = generate_dh_public_key_email_html(
            receiver_email=receiver_email,
            session_id=session_id,
            public_key_b64=public_key_b64,
            sender_email=sender_email
        )
        
        # Plain text fallback
        text_content = f"""
Key-Bridge Secure Key Exchange

Session ID: {session_id}

{'Sender: ' + sender_email if sender_email else 'A sender'} has initiated a secure file transfer session with you.

SENDER'S PUBLIC KEY (Base64):
{public_key_b64}

DELIVERY METHOD: Secure Email (MITM-Protected)

This key has been sent via email to protect against Man-in-the-Middle attacks. An attacker would need to compromise both the application AND your email to perform an MITM attack.

Next Steps:
1. Log in to Key-Bridge
2. Navigate to session: {session_id}
3. Complete the key exchange
4. Access your secure files

SECURITY NOTE:
- Do not forward this email
- Verify the Session ID matches what you expect
- This email contains cryptographic material

---
Key-Bridge Secure Platform
        """
        
        # Attach parts
        msg.attach(MIMEText(text_content, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))
        
        # Send email
        with smtplib.SMTP(config['host'], config['port']) as server:
            server.starttls()
            if config['username'] and config['password']:
                server.login(config['username'], config['password'])
            server.send_message(msg)
        
        logger.info("DH public key email sent successfully", email=receiver_email, session_id=session_id)
        return True
        
    except Exception as e:
        logger.error("Failed to send DH public key email", error=str(e), email=receiver_email)
        return False


def shutdown_email_worker():
    """
    Gracefully shutdown the email worker thread pool.
    Call this when the application is shutting down.
    """
    logger.info("Shutting down email worker thread pool...")
    EMAIL_EXECUTOR.shutdown(wait=True, cancel_futures=False)
    logger.info("Email worker thread pool shutdown complete")
