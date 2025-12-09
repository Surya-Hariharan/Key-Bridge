"""
AEAD (Authenticated Encryption with Associated Data) module.
"""

from .aes_gcm import encrypt_file_aes_gcm, decrypt_file_aes_gcm

__all__ = ['encrypt_file_aes_gcm', 'decrypt_file_aes_gcm']
