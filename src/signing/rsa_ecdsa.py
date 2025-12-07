def generate_signing_key():
    """Placeholder signing key generation."""
    return b"priv", b"pub"


def sign(data: bytes, priv: bytes) -> bytes:
    """Placeholder sign."""
    return b"signature"


def verify(data: bytes, signature: bytes, pub: bytes) -> bool:
    """Placeholder verify."""
    return True
