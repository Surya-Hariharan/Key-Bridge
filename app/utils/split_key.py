"""
Split-key utilities for secure key management
Splits AES keys into server and client halves for two-factor encryption
"""

import os
import hashlib
from typing import Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import structlog

logger = structlog.get_logger(__name__)

# Import settings to load master key from environment
try:
    from ..config.settings import settings
except ImportError:
    settings = None


class SplitKeyManager:
    """
    Manages split-key encryption for two-factor security.
    
    AES key is split into:
    - Server half: Encrypted and stored in database
    - Client half: Sent via OOB email
    
    Both halves required for decryption.
    """
    
    # Server master key for encrypting key fragments
    # In production, load from environment or HSM
    _MASTER_KEY = None
    
    @staticmethod
    def initialize_master_key(key: bytes = None):
        """
        Initialize or set the server master key.
        
        Args:
            key: 32-byte master key. If None, loads from settings or generates random key.
        """
        if key is None:
            # Try to load from settings/environment
            if settings and settings.MASTER_KEY:
                try:
                    key = bytes.fromhex(settings.MASTER_KEY)
                    logger.info("Master key loaded from environment configuration")
                except Exception as e:
                    logger.error("Failed to load master key from environment", error=str(e))
                    key = None
            
            # If still None, generate ephemeral key
            if key is None:
                key = os.urandom(32)
                logger.warning(
                    "Generated ephemeral master key - will not persist across restarts. "
                    "Set MASTER_KEY in .env for production use.",
                    key_hash=hashlib.sha256(key).hexdigest()[:16]
                )
        
        if len(key) != 32:
            raise ValueError("Master key must be 32 bytes")
        
        SplitKeyManager._MASTER_KEY = key
        logger.info("Master key initialized successfully")
    
    @staticmethod
    def get_master_key() -> bytes:
        """Get the master key, initializing if needed."""
        if SplitKeyManager._MASTER_KEY is None:
            SplitKeyManager.initialize_master_key()
        return SplitKeyManager._MASTER_KEY
    
    @staticmethod
    def split_key(aes_key: bytes) -> Tuple[bytes, bytes]:
        """
        Split AES key into two equal halves.
        
        Args:
            aes_key: 32-byte AES-256 key
            
        Returns:
            tuple: (server_half, client_half) - each 16 bytes
        """
        if len(aes_key) != 32:
            raise ValueError("AES key must be 32 bytes")
        
        server_half = aes_key[:16]
        client_half = aes_key[16:]
        
        logger.debug(
            "Key split",
            server_half_hash=hashlib.sha256(server_half).hexdigest()[:8],
            client_half_hash=hashlib.sha256(client_half).hexdigest()[:8]
        )
        
        return server_half, client_half
    
    @staticmethod
    def reassemble_key(server_half: bytes, client_half: bytes) -> bytes:
        """
        Reassemble AES key from two halves.
        
        Args:
            server_half: 16-byte server half
            client_half: 16-byte client half
            
        Returns:
            bytes: 32-byte AES-256 key
        """
        if len(server_half) != 16:
            raise ValueError("Server half must be 16 bytes")
        if len(client_half) != 16:
            raise ValueError("Client half must be 16 bytes")
        
        aes_key = server_half + client_half
        
        logger.debug(
            "Key reassembled",
            key_hash=hashlib.sha256(aes_key).hexdigest()[:8]
        )
        
        return aes_key
    
    @staticmethod
    def encrypt_server_half(server_half: bytes) -> Tuple[bytes, bytes]:
        """
        Encrypt server half using master key.
        
        Args:
            server_half: 16-byte server key half
            
        Returns:
            tuple: (encrypted_data, iv)
        """
        if len(server_half) != 16:
            raise ValueError("Server half must be 16 bytes")
        
        master_key = SplitKeyManager.get_master_key()
        
        # Generate random IV
        iv = os.urandom(12)
        
        # Encrypt with AES-GCM
        aesgcm = AESGCM(master_key)
        encrypted = aesgcm.encrypt(iv, server_half, None)
        
        logger.debug(
            "Server half encrypted",
            encrypted_length=len(encrypted)
        )
        
        return encrypted, iv
    
    @staticmethod
    def decrypt_server_half(encrypted_data: bytes, iv: bytes) -> bytes:
        """
        Decrypt server half using master key.
        
        Args:
            encrypted_data: Encrypted server half
            iv: 12-byte IV used for encryption
            
        Returns:
            bytes: 16-byte server key half
        """
        master_key = SplitKeyManager.get_master_key()
        
        try:
            # Decrypt with AES-GCM
            aesgcm = AESGCM(master_key)
            server_half = aesgcm.decrypt(iv, encrypted_data, None)
            
            if len(server_half) != 16:
                raise ValueError("Decrypted server half is not 16 bytes")
            
            logger.debug("Server half decrypted successfully")
            
            return server_half
            
        except Exception as e:
            logger.error("Failed to decrypt server half", error=str(e))
            raise ValueError("Invalid encrypted server half or IV")
    
    @staticmethod
    def hash_client_half(client_half: bytes) -> str:
        """
        Hash client half for verification without storing plaintext.
        
        Args:
            client_half: 16-byte client key half
            
        Returns:
            str: Hex-encoded SHA-256 hash
        """
        return hashlib.sha256(client_half).hexdigest()
    
    @staticmethod
    def verify_client_half(client_half: bytes, expected_hash: str) -> bool:
        """
        Verify client half matches expected hash.
        
        Args:
            client_half: 16-byte client key half
            expected_hash: Expected SHA-256 hash
            
        Returns:
            bool: True if hash matches
        """
        computed_hash = SplitKeyManager.hash_client_half(client_half)
        return computed_hash == expected_hash
    
    @staticmethod
    def validate_key_halves(server_half: bytes, client_half: bytes) -> bool:
        """
        Validate that key halves are correct size.
        
        Args:
            server_half: Server key half
            client_half: Client key half
            
        Returns:
            bool: True if both halves are valid
        """
        return len(server_half) == 16 and len(client_half) == 16
    
    @staticmethod
    def encode_client_half_for_email(client_half: bytes) -> str:
        """
        Encode client half for safe email transmission.
        
        Uses base64url encoding (URL-safe, no padding).
        
        Args:
            client_half: 16-byte client key half
            
        Returns:
            str: Base64url-encoded string
        """
        import base64
        return base64.urlsafe_b64encode(client_half).decode('ascii').rstrip('=')
    
    @staticmethod
    def decode_client_half_from_email(encoded: str) -> bytes:
        """
        Decode client half from email-safe encoding.
        
        Args:
            encoded: Base64url-encoded string
            
        Returns:
            bytes: 16-byte client key half
        """
        import base64
        # Add padding if needed
        padding = 4 - (len(encoded) % 4)
        if padding != 4:
            encoded += '=' * padding
        
        try:
            client_half = base64.urlsafe_b64decode(encoded)
            
            if len(client_half) != 16:
                raise ValueError("Decoded key half is not 16 bytes")
            
            return client_half
            
        except Exception as e:
            logger.error("Failed to decode client half", error=str(e))
            raise ValueError("Invalid encoded key half")


class KeyFragmentExpiry:
    """Manages key fragment expiry and validation."""
    
    @staticmethod
    def is_expired(expires_at) -> bool:
        """
        Check if key fragment has expired.
        
        Args:
            expires_at: datetime object
            
        Returns:
            bool: True if expired
        """
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        
        # Handle timezone-naive datetimes
        if expires_at.tzinfo is None:
            from datetime import timezone as tz
            expires_at = expires_at.replace(tzinfo=tz.utc)
        
        return now >= expires_at
    
    @staticmethod
    def calculate_expiry_hours(hours: int = 24):
        """
        Calculate expiry timestamp.
        
        Args:
            hours: Hours until expiry
            
        Returns:
            datetime: Expiry timestamp
        """
        from datetime import datetime, timedelta, timezone
        return datetime.now(timezone.utc) + timedelta(hours=hours)
    
    @staticmethod
    def time_until_expiry(expires_at) -> int:
        """
        Calculate seconds until expiry.
        
        Args:
            expires_at: datetime object
            
        Returns:
            int: Seconds until expiry (negative if expired)
        """
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        
        # Handle timezone-naive datetimes
        if expires_at.tzinfo is None:
            from datetime import timezone as tz
            expires_at = expires_at.replace(tzinfo=tz.utc)
        
        delta = expires_at - now
        return int(delta.total_seconds())
