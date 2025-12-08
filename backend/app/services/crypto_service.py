import os
import base64
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def generate_ephemeral_keys() -> tuple[str, str]:
    priv = x25519.X25519PrivateKey.generate()
    pub = priv.public_key().public_bytes_raw()
    return base64.b64encode(priv.private_bytes_raw()).decode(), base64.b64encode(pub).decode()


def compute_shared_secret(server_priv_b64: str, client_pub_b64: str) -> bytes:
    server_priv = x25519.X25519PrivateKey.from_private_bytes(base64.b64decode(server_priv_b64))
    client_pub = x25519.X25519PublicKey.from_public_bytes(base64.b64decode(client_pub_b64))
    shared = server_priv.exchange(client_pub)
    return shared


def derive_keys(shared_secret: bytes, info: bytes = b"dh-oob") -> tuple[bytes, bytes]:
    hkdf = HKDF(algorithm=hashes.SHA256(), length=64, salt=None, info=info)
    okm = hkdf.derive(shared_secret)
    s_a = okm[:32]
    s_b = okm[32:]
    return s_a, s_b


def encrypt_aes_gcm(key: bytes, plaintext: bytes, aad: bytes = b"") -> tuple[bytes, bytes, bytes]:
    """
    Encrypts using AES-GCM.
    Returns (nonce, ciphertext, tag).
    """
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ct_with_tag = aesgcm.encrypt(nonce, plaintext, aad)
    # AESGCM.encrypt returns ciphertext||tag; split last 16 bytes as tag
    tag = ct_with_tag[-16:]
    ciphertext = ct_with_tag[:-16]
    return nonce, ciphertext, tag


def decrypt_aes_gcm(key: bytes, nonce: bytes, ciphertext: bytes, tag: bytes, aad: bytes = b"") -> bytes:
    """
    Decrypts AES-GCM given components and returns plaintext.
    """
    aesgcm = AESGCM(key)
    combined = ciphertext + tag
    plaintext = aesgcm.decrypt(nonce, combined, aad)
    return plaintext
