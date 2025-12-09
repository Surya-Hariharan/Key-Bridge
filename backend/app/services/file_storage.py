"""
File storage service for encrypted files

Handles secure storage and retrieval of encrypted files.
"""

import os
import uuid
import hashlib
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime, timezone


class FileStorageService:
    """
    Service for managing encrypted file storage.
    
    Files are stored with:
    - Unique file_id as filename
    - SHA-256 checksum for integrity
    - Encrypted with AES-GCM (nonce + ciphertext)
    """
    
    def __init__(self, storage_path: str = "./data/encrypted_messages"):
        """
        Initialize file storage service.
        
        Args:
            storage_path: Base directory for file storage
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def save_encrypted_file(
        self,
        file_id: uuid.UUID,
        ciphertext: bytes,
        compute_checksum: bool = True
    ) -> Tuple[str, Optional[str]]:
        """
        Save encrypted file to storage.
        
        Args:
            file_id: UUID for the file
            ciphertext: Encrypted file data (includes AES-GCM tag)
            compute_checksum: Whether to compute SHA-256 checksum
        
        Returns:
            Tuple of (file_path, ciphertext_sha256)
        """
        file_path = self.storage_path / f"{file_id}.enc"
        
        # Write file
        with open(file_path, 'wb') as f:
            f.write(ciphertext)
        
        # Compute checksum if requested
        checksum = None
        if compute_checksum:
            checksum = hashlib.sha256(ciphertext).hexdigest()
        
        return (str(file_path), checksum)
    
    def read_encrypted_file(self, file_path: str) -> bytes:
        """
        Read encrypted file from storage.
        
        Args:
            file_path: Path to encrypted file
        
        Returns:
            Encrypted file data
        
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        with open(file_path, 'rb') as f:
            return f.read()
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from storage.
        
        Args:
            file_path: Path to file
        
        Returns:
            True if deleted, False if not found
        """
        try:
            os.remove(file_path)
            return True
        except FileNotFoundError:
            return False
    
    def get_file_size(self, file_path: str) -> int:
        """
        Get file size in bytes.
        
        Args:
            file_path: Path to file
        
        Returns:
            File size in bytes
        """
        return os.path.getsize(file_path)
