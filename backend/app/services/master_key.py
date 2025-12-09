"""
Master key encryption service

Handles encryption/decryption of sensitive data (S_A) using MASTER_KEY from environment.
"""

import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import secrets


class MasterKeyService:
    """
    Service for encrypting/decrypting data with MASTER_KEY.
    
    Used to encrypt S_A before storing in database.
    """
    
    def __init__(self, master_key_b64: str):
        """
        Initialize master key service.
        
        Args:
            master_key_b64: Base64-encoded 256-bit master key
        """
        self.master_key = base64.b64decode(master_key_b64)
        if len(self.master_key) != 32:
            raise ValueError("MASTER_KEY must be 256 bits (32 bytes)")
    
    def encrypt(self, plaintext: bytes) -> dict:
        """
        Encrypt data with MASTER_KEY using AES-GCM.
        
        Args:
            plaintext: Data to encrypt
        
        Returns:
            Dict with {ciphertext: str (hex), nonce: str (hex)}
        """
        nonce = secrets.token_bytes(12)  # 96-bit nonce
        aesgcm = AESGCM(self.master_key)
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)
        
        return {
            "ciphertext": ciphertext.hex(),
            "nonce": nonce.hex()
        }
    
    def decrypt(self, ciphertext_hex: str, nonce_hex: str) -> bytes:
        """
        Decrypt data with MASTER_KEY.
        
        Args:
            ciphertext_hex: Hex-encoded ciphertext
            nonce_hex: Hex-encoded nonce
        
        Returns:
            Decrypted plaintext
        
        Raises:
            Exception: If decryption fails (wrong key or tampered data)
        """
        ciphertext = bytes.fromhex(ciphertext_hex)
        nonce = bytes.fromhex(nonce_hex)
        
        aesgcm = AESGCM(self.master_key)
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        
        return plaintext


def generate_master_key() -> str:
    """
    Generate a new 256-bit master key.
    
    Returns:
        Base64-encoded master key
    """
    key = secrets.token_bytes(32)
    return base64.b64encode(key).decode('utf-8')
