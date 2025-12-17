"""
Cryptographic services for DH key exchange and AES encryption
"""

import os
import base64
import hashlib
import hmac
from typing import Tuple, Dict, Any
from datetime import datetime, timezone

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import dh, x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidSignature
import structlog

try:
    from ..config.settings import settings
except ImportError:
    from app.config.settings import settings

logger = structlog.get_logger(__name__)


class CryptoService:
    """
    Cryptographic service for DH key exchange and AES encryption.
    
    Provides secure DH parameter generation, shared secret derivation,
    and AES-GCM encryption/decryption with proper key management.
    """
    
    def __init__(self):
        self.server_master_key = self._derive_server_master_key()
    
    def _derive_server_master_key(self) -> bytes:
        """Derive 32-byte master key from settings"""
        # WARNING: In production, use KMS or HSM!
        key_material = settings.server_master_key.encode('utf-8')
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'dh_research_master_key_salt',
            info=b'server_master_key_v1'
        )
        return hkdf.derive(key_material)
    
    def generate_dh_keypair(self) -> Tuple[bytes, bytes, Dict[str, Any]]:
        """
        Generate DH keypair using X25519 (recommended modern approach).
        
        Returns:
            Tuple of (private_key_bytes, public_key_bytes, params_dict)
        """
        try:
            # Use X25519 for modern ECDH (recommended over traditional DH)
            private_key = x25519.X25519PrivateKey.generate()
            public_key = private_key.public_key()
            
            # Serialize keys
            private_bytes = private_key.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption()
            )
            
            public_bytes = public_key.public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw
            )
            
            # Store parameters for reference
            params = {
                "algorithm": "X25519",
                "key_size": 32,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            logger.info("Generated X25519 keypair", 
                       public_key_len=len(public_bytes),
                       algorithm="X25519")
            
            return private_bytes, public_bytes, params
            
        except Exception as e:
            logger.error("Failed to generate DH keypair", error=str(e))
            raise
    
    def compute_shared_secret(self, private_key_bytes: bytes, peer_public_bytes: bytes) -> bytes:
        """
        Compute shared secret from private key and peer's public key.
        
        Args:
            private_key_bytes: Our private key (32 bytes for X25519)
            peer_public_bytes: Peer's public key (32 bytes for X25519)
            
        Returns:
            bytes: Shared secret (32 bytes)
        """
        try:
            # Reconstruct private key
            private_key = x25519.X25519PrivateKey.from_private_bytes(private_key_bytes)
            
            # Reconstruct peer public key
            peer_public_key = x25519.X25519PublicKey.from_public_bytes(peer_public_bytes)
            
            # Compute shared secret
            shared_secret = private_key.exchange(peer_public_key)
            
            logger.info("Computed DH shared secret", 
                       secret_len=len(shared_secret))
            
            return shared_secret
            
        except Exception as e:
            logger.error("Failed to compute shared secret", error=str(e))
            raise
    
    def derive_session_keys(self, shared_secret: bytes, session_id: str) -> Tuple[bytes, str]:
        """
        Derive AES key and human-readable display string from shared secret.
        
        Args:
            shared_secret: DH shared secret
            session_id: Session UUID for additional entropy
            
        Returns:
            Tuple of (aes_key, display_string)
        """
        try:
            # Derive AES-256 key for file encryption
            aes_kdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,  # 256-bit AES key
                salt=session_id.encode('utf-8'),
                info=b'dh_research_aes_key_v1'
            )
            aes_key = aes_kdf.derive(shared_secret)
            
            # Derive display string (deterministic, human-friendly)
            display_kdf = HKDF(
                algorithm=hashes.SHA256(),
                length=12,  # 96 bits -> 16 chars base32
                salt=session_id.encode('utf-8'),
                info=b'dh_research_display_key_v1'
            )
            display_bytes = display_kdf.derive(shared_secret)
            
            # Convert to base32 and take first 16 chars (remove padding)
            display_string = base64.b32encode(display_bytes).decode('ascii')[:16]
            
            logger.info("Derived session keys", 
                       aes_key_len=len(aes_key),
                       display_len=len(display_string))
            
            return aes_key, display_string
            
        except Exception as e:
            logger.error("Failed to derive session keys", error=str(e))
            raise
    
    def split_display_string(self, display_string: str) -> Tuple[str, str]:
        """
        Split 16-character display string into two 8-character halves.
        
        Args:
            display_string: 16-character display string
            
        Returns:
            Tuple of (half1_inband, half2_oob)
        """
        if len(display_string) != 16:
            raise ValueError(f"Display string must be 16 characters, got {len(display_string)}")
        
        half1 = display_string[:8]  # First 8 chars (in-band)
        half2 = display_string[8:]  # Last 8 chars (OOB)
        
        return half1, half2
    
    def hash_key_half(self, half: str, session_id: str) -> str:
        """
        Create secure hash of key half for verification.
        
        Args:
            half: 8-character key half
            session_id: Session UUID for salt
            
        Returns:
            str: HMAC hash for verification
        """
        # Use HMAC with master key for secure hashing
        key = self.server_master_key
        message = f"{half}:{session_id}".encode('utf-8')
        
        hmac_hash = hmac.new(key, message, hashlib.sha256).hexdigest()
        return hmac_hash
    
    def verify_key_half(self, half: str, session_id: str, stored_hash: str) -> bool:
        """
        Verify key half against stored hash.
        
        Args:
            half: User-provided key half
            session_id: Session UUID
            stored_hash: Stored HMAC hash
            
        Returns:
            bool: True if verification succeeds
        """
        try:
            computed_hash = self.hash_key_half(half, session_id)
            return hmac.compare_digest(computed_hash, stored_hash)
        except Exception as e:
            logger.error("Failed to verify key half", error=str(e))
            return False
    
    def encrypt_aes_key(self, aes_key: bytes) -> bytes:
        """
        Encrypt AES key with server master key for storage.
        
        Args:
            aes_key: 32-byte AES key to encrypt
            
        Returns:
            bytes: Encrypted key data (nonce + ciphertext + tag)
        """
        try:
            aesgcm = AESGCM(self.server_master_key)
            nonce = os.urandom(12)  # 96-bit nonce for GCM
            
            ciphertext = aesgcm.encrypt(nonce, aes_key, None)
            
            # Return nonce + ciphertext (ciphertext includes auth tag)
            return nonce + ciphertext
            
        except Exception as e:
            logger.error("Failed to encrypt AES key", error=str(e))
            raise
    
    def decrypt_aes_key(self, encrypted_key: bytes) -> bytes:
        """
        Decrypt AES key using server master key.
        
        Args:
            encrypted_key: Encrypted key data from storage
            
        Returns:
            bytes: 32-byte decrypted AES key
        """
        try:
            # Split nonce and ciphertext
            nonce = encrypted_key[:12]
            ciphertext = encrypted_key[12:]
            
            aesgcm = AESGCM(self.server_master_key)
            aes_key = aesgcm.decrypt(nonce, ciphertext, None)
            
            return aes_key
            
        except Exception as e:
            logger.error("Failed to decrypt AES key", error=str(e))
            raise
    
    def encrypt_file_data(self, data: bytes, aes_key: bytes) -> Tuple[bytes, bytes, bytes]:
        """
        Encrypt file data with AES-GCM.
        
        Args:
            data: File content to encrypt
            aes_key: 32-byte AES key
            
        Returns:
            Tuple of (ciphertext, nonce, tag)
        """
        try:
            aesgcm = AESGCM(aes_key)
            nonce = os.urandom(12)  # 96-bit nonce
            
            ciphertext_with_tag = aesgcm.encrypt(nonce, data, None)
            
            # Split ciphertext and tag
            ciphertext = ciphertext_with_tag[:-16]
            tag = ciphertext_with_tag[-16:]
            
            logger.info("Encrypted file data", 
                       original_size=len(data),
                       encrypted_size=len(ciphertext))
            
            return ciphertext, nonce, tag
            
        except Exception as e:
            logger.error("Failed to encrypt file data", error=str(e))
            raise
    
    def decrypt_file_data(self, ciphertext: bytes, nonce: bytes, tag: bytes, aes_key: bytes) -> bytes:
        """
        Decrypt file data with AES-GCM.
        
        Args:
            ciphertext: Encrypted file data
            nonce: 12-byte nonce
            tag: 16-byte authentication tag
            aes_key: 32-byte AES key
            
        Returns:
            bytes: Decrypted file data
        """
        try:
            aesgcm = AESGCM(aes_key)
            
            # Reconstruct ciphertext with tag
            ciphertext_with_tag = ciphertext + tag
            
            data = aesgcm.decrypt(nonce, ciphertext_with_tag, None)
            
            logger.info("Decrypted file data", 
                       decrypted_size=len(data))
            
            return data
            
        except Exception as e:
            logger.error("Failed to decrypt file data", error=str(e))
            raise