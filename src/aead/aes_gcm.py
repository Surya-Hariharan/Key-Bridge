"""
AES-GCM encryption and decryption for file handling.
"""

import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def encrypt_file_aes_gcm(plaintext: bytes, shared_secret: bytes) -> tuple[bytes, bytes, bytes]:
    """
    Encrypt file content using AES-256-GCM with shared secret.
    
    Args:
        plaintext: The file content to encrypt
        shared_secret: The DH shared secret (32 bytes)
    
    Returns:
        tuple: (ciphertext, nonce, tag) - tag is included in ciphertext with AESGCM
    """
    # Derive encryption key from shared secret using HKDF
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,  # 256-bit key
        salt=None,
        info=b'file-encryption-key'
    )
    encryption_key = hkdf.derive(shared_secret)
    
    # Generate random nonce (96 bits for GCM)
    nonce = os.urandom(12)
    
    # Encrypt with AES-GCM
    aesgcm = AESGCM(encryption_key)
    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext, None)
    
    # AESGCM.encrypt returns ciphertext + 16-byte tag appended
    # Split them for explicit storage
    ciphertext = ciphertext_with_tag[:-16]
    tag = ciphertext_with_tag[-16:]
    
    return ciphertext, nonce, tag


def decrypt_file_aes_gcm(ciphertext: bytes, nonce: bytes, tag: bytes, shared_secret: bytes) -> bytes:
    """
    Decrypt file content using AES-256-GCM with shared secret.
    
    Args:
        ciphertext: The encrypted file content
        nonce: The 12-byte nonce used during encryption
        tag: The 16-byte authentication tag
        shared_secret: The DH shared secret (32 bytes)
    
    Returns:
        bytes: The decrypted plaintext
    
    Raises:
        InvalidTag: If authentication fails (wrong key or tampered data)
    """
    # Derive encryption key from shared secret using HKDF
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b'file-encryption-key'
    )
    encryption_key = hkdf.derive(shared_secret)
    
    # Reconstruct ciphertext with tag for AESGCM.decrypt
    ciphertext_with_tag = ciphertext + tag
    
    # Decrypt with AES-GCM
    aesgcm = AESGCM(encryption_key)
    plaintext = aesgcm.decrypt(nonce, ciphertext_with_tag, None)
    
    return plaintext
