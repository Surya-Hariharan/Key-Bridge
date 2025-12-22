"""
OTP (One-Time Password) utilities
Generates and validates 6-digit OTP codes for email verification
"""

import secrets
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
import structlog

try:
    from ..database import db_manager
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    from app.database import db_manager

logger = structlog.get_logger(__name__)

# OTP Configuration
OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 10
MAX_OTP_ATTEMPTS = 5


def generate_otp() -> str:
    """
    Generate a secure 6-digit OTP code.
    
    Returns:
        6-digit numeric string
    """
    # Use secrets for cryptographically secure random number
    otp = ''.join(str(secrets.randbelow(10)) for _ in range(OTP_LENGTH))
    return otp


def validate_gmail_address(email: str) -> bool:
    """
    Strict Gmail address validation.
    Only allows properly formatted Gmail addresses.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid Gmail address, False otherwise
    """
    if not email:
        return False
    
    # Normalize to lowercase
    email = email.lower().strip()
    
    # Strict Gmail regex pattern
    # - Must start with alphanumeric or allowed special chars (.+_-)
    # - Must have exactly one @ symbol
    # - Must end with @gmail.com
    # - No spaces, no multiple @ symbols, no trailing dots
    gmail_pattern = r'^[a-z0-9][a-z0-9.+_-]*[a-z0-9]@gmail\.com$|^[a-z0-9]@gmail\.com$'
    
    if not re.match(gmail_pattern, email):
        return False
    
    # Additional checks
    if email.count('@') != 1:
        return False
    
    # Check for consecutive dots (invalid)
    if '..' in email:
        return False
    
    # Check username part (before @)
    username = email.split('@')[0]
    
    # Username must be 6-30 characters for Gmail
    if len(username) < 1 or len(username) > 30:
        return False
    
    # Cannot start or end with dot
    if username.startswith('.') or username.endswith('.'):
        return False
    
    return True


def create_otp(email: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Create and store a new OTP for the given email.
    Invalidates any previous OTPs for the same email.
    
    Args:
        email: Email address to generate OTP for
        
    Returns:
        Tuple of (otp_code, error_message)
    """
    try:
        # Validate Gmail address
        if not validate_gmail_address(email):
            return None, "Invalid Gmail address format"
        
        # Normalize email
        email = email.lower().strip()
        
        # Invalidate any existing unused OTPs for this email
        db_manager.execute_update(
            "UPDATE otp_codes SET verified = TRUE WHERE email = %s AND verified = FALSE",
            (email,)
        )
        
        # Generate new OTP
        otp_code = generate_otp()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRY_MINUTES)
        
        # Store OTP in database
        db_manager.execute_update(
            """
            INSERT INTO otp_codes (email, otp_code, expires_at)
            VALUES (%s, %s, %s)
            """,
            (email, otp_code, expires_at)
        )
        
        logger.info("OTP created", email=email, expires_in_minutes=OTP_EXPIRY_MINUTES)
        return otp_code, None
        
    except Exception as e:
        logger.error("Failed to create OTP", error=str(e), email=email)
        return None, f"Failed to generate OTP: {str(e)}"


def verify_otp(email: str, otp_code: str) -> Tuple[bool, Optional[str]]:
    """
    Verify an OTP code for the given email.
    
    Args:
        email: Email address
        otp_code: OTP code to verify
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        # Normalize inputs
        email = email.lower().strip()
        otp_code = otp_code.strip()
        
        # Validate OTP format
        if not re.match(r'^[0-9]{6}$', otp_code):
            return False, "Invalid OTP format"
        
        # Find the most recent unused OTP for this email
        result = db_manager.execute_query(
            """
            SELECT id, otp_code, expires_at, attempts
            FROM otp_codes
            WHERE email = %s AND verified = FALSE
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (email,)
        )
        
        if not result:
            return False, "No valid OTP found. Please request a new one."
        
        otp_id, stored_code, expires_at, attempts = result[0]
        
        # Check if expired
        if datetime.now(timezone.utc) > expires_at:
            db_manager.execute_update(
                "UPDATE otp_codes SET verified = TRUE WHERE id = %s",
                (otp_id,)
            )
            return False, "OTP has expired. Please request a new one."
        
        # Check max attempts
        if attempts >= MAX_OTP_ATTEMPTS:
            db_manager.execute_update(
                "UPDATE otp_codes SET verified = TRUE WHERE id = %s",
                (otp_id,)
            )
            return False, "Maximum verification attempts exceeded. Please request a new OTP."
        
        # Increment attempts
        db_manager.execute_update(
            "UPDATE otp_codes SET attempts = attempts + 1 WHERE id = %s",
            (otp_id,)
        )
        
        # Verify OTP code
        if otp_code != stored_code:
            remaining = MAX_OTP_ATTEMPTS - (attempts + 1)
            return False, f"Invalid OTP code. {remaining} attempts remaining."
        
        # Mark OTP as used and verified
        db_manager.execute_update(
            """
            UPDATE otp_codes 
            SET verified = TRUE, verified_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (otp_id,)
        )
        
        logger.info("OTP verified successfully", email=email)
        return True, None
        
    except Exception as e:
        logger.error("Failed to verify OTP", error=str(e), email=email)
        return False, f"Verification failed: {str(e)}"


def cleanup_expired_otps() -> int:
    """
    Clean up expired and old verified OTP codes.
    Should be called periodically by a maintenance task.
    
    Returns:
        Number of OTP records deleted
    """
    try:
        result = db_manager.execute_query("SELECT cleanup_expired_otps()")
        count = result[0][0] if result else 0
        logger.info("Cleaned up expired OTPs", count=count)
        return count
    except Exception as e:
        logger.error("Failed to cleanup expired OTPs", error=str(e))
        return 0
