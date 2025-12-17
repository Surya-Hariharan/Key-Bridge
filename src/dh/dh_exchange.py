"""Diffie-Hellman key exchange using X25519."""

from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey
)


def perform_exchange(priv_a: bytes, pub_b: bytes) -> bytes:
    """
    Perform X25519 key exchange to derive shared secret.
    
    Args:
        priv_a: Private key bytes (32 bytes)
        pub_b: Peer's public key bytes (32 bytes)
    
    Returns:
        bytes: Shared secret (32 bytes)
    """
    # Load private key from bytes
    private_key = X25519PrivateKey.from_private_bytes(priv_a)
    
    # Load peer's public key from bytes
    peer_public_key = X25519PublicKey.from_public_bytes(pub_b)
    
    # Compute shared secret
    shared_secret = private_key.exchange(peer_public_key)
    
    return shared_secret
