import os
import base64
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


def generate_ephemeral_keys():
    priv = x25519.X25519PrivateKey.generate()
    pub = priv.public_key().public_bytes_raw()
    return base64.b64encode(priv.private_bytes_raw()).decode(), base64.b64encode(pub).decode()


def compute_shared_secret(server_priv_b64: str, client_pub_b64: str) -> bytes:
    server_priv = x25519.X25519PrivateKey.from_private_bytes(base64.b64decode(server_priv_b64))
    client_pub = x25519.X25519PublicKey.from_public_bytes(base64.b64decode(client_pub_b64))
    shared = server_priv.exchange(client_pub)
    return shared


def derive_keys(shared_secret: bytes) -> tuple[str, str]:
    hkdf = HKDF(algorithm=hashes.SHA256(), length=64, salt=None, info=b"dh-oob")
    okm = hkdf.derive(shared_secret)
    s_a = base64.b64encode(okm[:32]).decode()
    s_b = base64.b64encode(okm[32:]).decode()
    return s_a, s_b
from ...src.dh import dh_keygen, dh_exchange, dh_kdf  # type: ignore
from ...src.aead import aes_gcm  # type: ignore
from ..exceptions.crypto_exceptions import VRHMismatchError

def generate_ephemeral_keys():
    return dh_keygen.generate_keypair()

def compute_shared_secret(priv: bytes, peer_pub: bytes) -> bytes:
    return dh_exchange.perform_exchange(priv, peer_pub)

def derive_keys(shared_secret: bytes, info: bytes = b""):
    k = dh_kdf.kdf(shared_secret, info, length=64)
    s_a = k[:32]
    s_b = k[32:64]
    return s_a, s_b

def encrypt_with_aead(plaintext: bytes, key: bytes, aad: bytes = b""):
    return aes_gcm.encrypt(key, plaintext, aad)

def decrypt_with_aead(ciphertext: bytes, key: bytes, nonce: bytes, tag: bytes, aad: bytes = b""):
    return aes_gcm.decrypt(key, nonce, ciphertext, tag, aad)
