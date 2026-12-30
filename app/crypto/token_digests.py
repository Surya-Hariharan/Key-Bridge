"""Digest high-entropy opaque tokens before persistence."""
from hashlib import sha256


def token_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()
