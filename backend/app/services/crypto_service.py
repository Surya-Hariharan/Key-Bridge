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
