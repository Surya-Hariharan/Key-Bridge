"""Encrypt transfer notes under a purpose-specific server key."""

from secrets import token_bytes
from uuid import UUID

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.crypto.master_keys import get_master_key


def _note_cipher(key_id):
    master_key = get_master_key(key_id)
    if master_key is None:
        raise ValueError("Transfer note key is unavailable")
    note_key = HKDF(
        algorithm=hashes.SHA256(), length=32, salt=None, info=b"keybridge/transfer-note/v1",
    ).derive(master_key)
    return AESGCM(note_key)


def encrypt_note(session_id, note, key_id):
    nonce = token_bytes(12)
    return nonce + _note_cipher(key_id).encrypt(nonce, note.encode("utf-8"), UUID(str(session_id)).bytes)


def decrypt_note(session_id, envelope, key_id):
    if envelope is None:
        return ""
    envelope = bytes(envelope)
    return _note_cipher(key_id).decrypt(
        envelope[:12], envelope[12:], UUID(str(session_id)).bytes,
    ).decode("utf-8")
