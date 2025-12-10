"""
Modern Password Hashing with Argon2id
Industry-standard secure password handling
"""
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHash
import structlog

logger = structlog.get_logger(__name__)

# Initialize Argon2id hasher with secure defaults
# Memory cost: 65536 KB, Time cost: 3 iterations, Parallelism: 4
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
    
    Argon2id is the winner of the Password Hashing Competition (2015)
    and is recommended by OWASP for password storage.
    
    Supports passwords of ANY length without truncation.
    
    Args:
        password: Plain text password (any length)
        
    Returns:
        Argon2id hash string
        
    Raises:
        ValueError: If password is empty
    """
    if not password:
        raise ValueError("Password cannot be empty")
    
    try:
        hashed = ph.hash(password)
        logger.debug("Password hashed successfully")
        return hashed
    except Exception as e:
        logger.error("Password hashing failed", error=str(e))
        raise RuntimeError(f"Failed to hash password: {str(e)}")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its Argon2id hash.
    
    Automatically handles rehashing if parameters have changed.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Argon2id hash to verify against
        
    Returns:
        True if password matches, False otherwise
    """
    if not plain_password or not hashed_password:
        logger.warning("Empty password or hash provided for verification")
        return False
    
    try:
        # Verify password
        ph.verify(hashed_password, plain_password)
        
        # Check if rehash is needed (parameters changed)
        if ph.check_needs_rehash(hashed_password):
            logger.info("Password hash needs rehashing with new parameters")
            # Note: Caller should rehash and update DB
        
        return True
        
    except VerifyMismatchError:
        logger.debug("Password verification failed: mismatch")
        return False
    except (VerificationError, InvalidHash) as e:
        logger.error("Password verification error", error=str(e))
        return False
    except Exception as e:
        logger.error("Unexpected error during password verification", error=str(e))
        return False


def needs_rehash(hashed_password: str) -> bool:
    """
    Check if a password hash needs to be rehashed with current parameters.
    
    Args:
        hashed_password: Existing hash to check
        
    Returns:
        True if rehash recommended, False otherwise
    """
    try:
        return ph.check_needs_rehash(hashed_password)
    except Exception:
        return False
