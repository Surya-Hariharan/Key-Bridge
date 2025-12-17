"""Key derivation function for DH shared secrets."""

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def kdf(shared_secret: bytes, info: bytes = b"", length: int = 32, salt: bytes = None) -> bytes:
    """
    Derive symmetric key from DH shared secret using HKDF-SHA256.
    
    Args:
        shared_secret: The DH shared secret (32 bytes)
        info: Context and application specific information
        length: Desired output key length in bytes (default: 32)
        salt: Optional salt value (default: None)
    
    Returns:
        bytes: Derived symmetric key of specified length
    """
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=length,
        salt=salt,
        info=info
    )
    
    derived_key = hkdf.derive(shared_secret)
    return derived_key
