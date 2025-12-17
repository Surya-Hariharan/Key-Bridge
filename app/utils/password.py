"""
Password utilities using Argon2id
High-security password hashing with no length limits
"""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHash
import structlog

logger = structlog.get_logger(__name__)

# Initialize Argon2 Password Hasher with secure parameters
# time_cost=3, memory_cost=65536 (64MB), parallelism=4
ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16
)


def hash_password(password: str) -> str:
    """
    Hash a password using Argon2id algorithm.
    Supports unlimited password length.
    
    Args:
        password: Plain text password
        
    Returns:
        Argon2id hash string
    """
    try:
        hashed = ph.hash(password)
        logger.debug("Password hashed successfully")
        return hashed
    except Exception as e:
        logger.error("Password hashing failed", error=str(e))
        raise


def verify_password(password: str, password_hash: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        password: Plain text password
        password_hash: Argon2id hash to verify against
        
    Returns:
        True if password matches, False otherwise
    """
    try:
        ph.verify(password_hash, password)
        logger.debug("Password verified successfully")
        return True
    except VerifyMismatchError:
        logger.debug("Password verification failed - mismatch")
        return False
    except InvalidHash as e:
        logger.error("Invalid password hash", error=str(e))
        return False
    except Exception as e:
        logger.error("Password verification error", error=str(e))
        return False


def needs_rehash(password_hash: str) -> bool:
    """
    Check if a password hash needs to be rehashed with current parameters.
    
    Args:
        password_hash: Argon2id hash to check
        
    Returns:
        True if rehash needed, False otherwise
    """
    try:
        return ph.check_needs_rehash(password_hash)
    except Exception:
        return False
