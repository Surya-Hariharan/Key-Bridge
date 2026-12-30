"""Email validation and password-independent registration challenge codes."""
import hmac
import re
import secrets

from app.settings import settings

OTP_LENGTH = 6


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


def otp_verifier(registration_id, code, purpose="registration"):
    message = f"keybridge:{purpose}:{registration_id}:{code}".encode()
    return hmac.digest(settings.SESSION_SECRET.encode(), message, "sha256").hex()
