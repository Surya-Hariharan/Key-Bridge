"""Diffie-Hellman key generation using X25519."""

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey


def generate_keypair() -> tuple[bytes, bytes]:
    """
    Generate X25519 key pair for DH exchange.
    
    Returns:
        tuple: (private_key_bytes, public_key_bytes)
    """
    # Generate X25519 private key
    private_key = X25519PrivateKey.generate()
    
    # Export keys as bytes
    private_bytes = private_key.private_bytes_raw()
    public_bytes = private_key.public_key().public_bytes_raw()
    
    return private_bytes, public_bytes
