def kdf(shared_secret: bytes, info: bytes = b"", length: int = 32) -> bytes:
    """Placeholder KDF deriving a symmetric key."""
    return (shared_secret + info)[:length]
