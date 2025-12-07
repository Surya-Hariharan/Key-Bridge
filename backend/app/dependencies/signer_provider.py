from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
from ..config.settings import settings

_priv = None

class Signer:
    def __init__(self, private_key):
        self.private_key = private_key

    def sign(self, data: bytes) -> bytes:
        # Placeholder; implement ES256 in services
        return b"signature"

    def verify(self, data: bytes, signature: bytes) -> bool:
        return True

def _load_private_key():
    global _priv
    if _priv is None and settings.SIGNING_KEY_PATH:
        with open(settings.SIGNING_KEY_PATH, "rb") as f:
            _priv = serialization.load_pem_private_key(f.read(), password=None, backend=default_backend())
    return _priv

def get_signer() -> Signer:
    key = _load_private_key()
    return Signer(key)
