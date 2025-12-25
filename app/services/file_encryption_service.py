"""
File encryption service with split-key security
Handles file upload, encryption, storage, and decryption

ALL FILES ARE ENCRYPTED WITH AES-256-GCM:
- PDF, CSV, IPYNB, Excel, TXT, Word, Docs, and all other file types
- Files are NEVER stored in plain text
- Industry-standard encryption with authenticated encryption
"""

import os
import uuid
import hashlib
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
from pathlib import Path
import structlog

from ..database import db_manager
from ..utils.split_key import SplitKeyManager, KeyFragmentExpiry
from ..utils.file_type_validator import FileTypeValidator
from .crypto_enforcement_service import CryptoEnforcementService

logger = structlog.get_logger(__name__)


class FileEncryptionService:
    """
    Secure file encryption with split-key protection.
    
    Flow:
    1. Derive session key from DH exchange
    2. Encrypt file with AES-GCM
    3. Split session key into server/client halves
    4. Store server half encrypted in DB
    5. Send client half via OOB email
    6. Store encrypted file on disk
    """
    
    # Base directory for encrypted files
    ENCRYPTED_FILES_DIR = Path("data/encrypted_messages")
    
    @staticmethod
    def ensure_storage_directory():
        """Create encrypted files directory if it doesn't exist."""
        FileEncryptionService.ENCRYPTED_FILES_DIR.mkdir(parents=True, exist_ok=True)
        logger.debug("Storage directory ready", path=str(FileEncryptionService.ENCRYPTED_FILES_DIR))
    
    @staticmethod
    def upload_and_encrypt_file(
        session_id: str,
        user_id: str,
        private_key: bytes,
        peer_public_key: bytes,
        file_data: bytes,
        original_filename: str,
        content_type: str = None,
        max_downloads: int = -1,
        key_expiry_hours: int = 24
    ) -> Optional[Dict[str, Any]]:
        """
        Upload file, encrypt with session key, and split key.
        
        Args:
            session_id: Session UUID
            user_id: Uploader's user ID
            private_key: User's private DH key
            peer_public_key: Peer's public DH key
            file_data: File content bytes
            original_filename: Original file name
            content_type: MIME type
            max_downloads: Max download attempts (-1 = unlimited)
            key_expiry_hours: Key fragment expiry in hours
            
        Returns:
            dict: {
                'file_id': UUID,
                'session_id': UUID,
                'encrypted_path': str,
                'client_half_encoded': str,  # For OOB delivery
                'expiry': datetime
            }
        """
        try:
            FileEncryptionService.ensure_storage_directory()
            
            # Validate and detect file type
            is_supported, support_msg = FileTypeValidator.is_supported_type(original_filename)
            is_valid, validation_msg = FileTypeValidator.validate_file_content(
                original_filename,
                file_data
            )
            
            # Detect accurate content type if not provided
            if not content_type or content_type == 'application/octet-stream':
                content_type = FileTypeValidator.detect_content_type(
                    original_filename,
                    file_data
                )
            
            file_category = FileTypeValidator.get_file_category(content_type)
            
            # Calculate file hash for integrity verification
            file_hash = hashlib.sha256(file_data).hexdigest()
            file_size = len(file_data)
            
            logger.info(
                "Starting DH-based file encryption (AES-256-GCM)",
                session_id=session_id,
                filename=original_filename,
                file_size=file_size,
                content_type=content_type,
                category=file_category,
                is_supported=is_supported,
                is_valid=is_valid
            )
            
            # Encrypt file using crypto enforcement service with DH-derived key
            # This uses AES-256-GCM with key derived from Diffie-Hellman exchange
            encrypted_result = CryptoEnforcementService.encrypt_file_for_session(
                session_id=session_id,
                private_key=private_key,
                peer_public_key=peer_public_key,
                file_data=file_data
            )
            
            if not encrypted_result:
                logger.error("File encryption failed", session_id=session_id)
                return None
            
            ciphertext = encrypted_result['ciphertext']
            nonce = encrypted_result['nonce']
            tag = encrypted_result['tag']
            
            # Generate unique file path
            file_id = str(uuid.uuid4())
            file_extension = Path(original_filename).suffix
            encrypted_filename = f"{file_id}{file_extension}.enc"
            file_path = FileEncryptionService.ENCRYPTED_FILES_DIR / session_id / encrypted_filename
            
            # Create session directory
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write encrypted file to disk
            with open(file_path, 'wb') as f:
                f.write(ciphertext)
            
            logger.info(
                "Encrypted file written to disk",
                file_path=str(file_path),
                encrypted_size=len(ciphertext)
            )
            
            # Get the session key that was used for encryption
            # (Derive it again for key splitting)
            session_key = CryptoEnforcementService.derive_session_key(
                private_key=private_key,
                peer_public_key=peer_public_key,
                session_id=session_id,
                validate_vrh=True
            )
            
            if not session_key:
                # Clean up file
                os.remove(file_path)
                logger.error("Failed to derive session key for splitting", session_id=session_id)
                return None
            
            # Split the session key
            server_half, client_half = SplitKeyManager.split_key(session_key)
            
            # Encrypt server half with master key
            encrypted_server_half, server_iv = SplitKeyManager.encrypt_server_half(server_half)
            
            # Calculate expiry
            expires_at = KeyFragmentExpiry.calculate_expiry_hours(key_expiry_hours)
            
            # Hash client half for verification
            client_half_hash = SplitKeyManager.hash_client_half(client_half)
            
            # Get receiver email for OOB delivery
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT receiver_email FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    os.remove(file_path)
                    logger.error("Session not found", session_id=session_id)
                    return None
                
                receiver_email = session['receiver_email']
            
            # Store metadata in database
            with db_manager.get_cursor() as cursor:
                # Store encrypted file metadata
                cursor.execute(
                    """
                    INSERT INTO encrypted_files (
                        id, session_id, file_path, original_filename,
                        file_size_bytes, encrypted_size_bytes,
                        nonce, tag, uploaded_by,
                        content_type, checksum_sha256, max_downloads
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        file_id,
                        session_id,
                        str(file_path.relative_to(FileEncryptionService.ENCRYPTED_FILES_DIR.parent)),
                        original_filename,
                        file_size,
                        len(ciphertext),
                        nonce,
                        tag,
                        user_id,
                        content_type,
                        file_hash,
                        max_downloads
                    )
                )
                
                # Store key fragments
                cursor.execute(
                    """
                    INSERT INTO key_fragments (
                        session_id, server_half_encrypted, server_half_iv,
                        client_half_recipient_email, expires_at
                    ) VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        session_id,
                        encrypted_server_half,
                        server_iv,
                        receiver_email,
                        expires_at
                    )
                )
                
                # Create OOB delivery record
                cursor.execute(
                    """
                    INSERT INTO oob_deliveries (
                        session_id, recipient_email, key_fragment_length,
                        key_fragment_hash, expires_at
                    ) VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        session_id,
                        receiver_email,
                        len(client_half),
                        client_half_hash,
                        expires_at
                    )
                )
            
            logger.info(
                "File encryption completed",
                file_id=file_id,
                session_id=session_id,
                expires_at=expires_at.isoformat()
            )
            
            # Encode client half for email delivery
            client_half_encoded = SplitKeyManager.encode_client_half_for_email(client_half)
            
            return {
                'file_id': file_id,
                'session_id': session_id,
                'encrypted_path': str(file_path),
                'original_filename': original_filename,
                'file_size': file_size,
                'encrypted_size': len(ciphertext),
                'client_half_encoded': client_half_encoded,
                'receiver_email': receiver_email,
                'expires_at': expires_at.isoformat(),
                'max_downloads': max_downloads
            }
            
        except Exception as e:
            logger.error("File encryption failed", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def access_file_with_key(
        session_id: str,
        user_id: str,
        client_half_encoded: str,
        file_id: str = None  # NEW: Optional specific file ID
    ) -> Optional[Dict[str, Any]]:
        """
        Access encrypted file by providing client key half.
        
        Validates both key halves and expiry before allowing access.
        
        Args:
            session_id: Session UUID
            user_id: Requesting user ID
            client_half_encoded: Base64url-encoded client key half
            file_id: Optional specific file ID (for multi-file sessions)
            
        Returns:
            dict: Access information or None if invalid
        """
        try:
            # First, check if session uses temporary encryption (files uploaded during creation)
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT metadata FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session_result = cursor.fetchone()
                
                if session_result and session_result['metadata']:
                    metadata = session_result['metadata']
                    temp_key_hex = metadata.get('temp_encryption_key')
                    
                    if temp_key_hex:
                        # This session uses temporary encryption
                        # Just verify the client_half matches the key_share
                        if client_half_encoded != metadata.get('key_share', ''):
                            logger.warning(
                                "Invalid key share for temp-encrypted session",
                                session_id=session_id
                            )
                            return None
                        
                        # Use temporary key for decryption
                        full_key = bytes.fromhex(temp_key_hex)
                        
                        # Get file metadata
                        file_query = """
                            SELECT 
                                id, file_path, original_filename, nonce, tag,
                                file_size_bytes, download_count, max_downloads,
                                is_deleted
                            FROM encrypted_files
                            WHERE session_id = %s
                        """
                        file_params = [session_id]
                        
                        if file_id:
                            file_query += " AND id = %s"
                            file_params.append(file_id)
                        else:
                            file_query += " ORDER BY uploaded_at ASC LIMIT 1"
                        
                        cursor.execute(file_query, file_params)
                        file_info = cursor.fetchone()
                        
                        if not file_info or file_info['is_deleted']:
                            logger.warning("File not found or deleted", session_id=session_id)
                            return None
                        
                        logger.info(
                            "File access granted (temp encryption)",
                            session_id=session_id,
                            user_id=user_id,
                            file_id=file_info['id']
                        )
                        
                        return {
                            'session_id': session_id,
                            'file_id': file_info['id'],
                            'file_path': file_info['file_path'],
                            'original_filename': file_info['original_filename'],
                            'file_size': file_info['file_size_bytes'],
                            'nonce': bytes(file_info['nonce']),
                            'tag': bytes(file_info['tag']),
                            'session_key': full_key,
                            'download_count': file_info['download_count'],
                            'max_downloads': file_info['max_downloads']
                        }
            
            # Fallback to traditional split-key approach
            # Decode client half
            client_half = SplitKeyManager.decode_client_half_from_email(client_half_encoded)
            
            with db_manager.get_cursor() as cursor:
                # Get key fragment
                cursor.execute(
                    """
                    SELECT 
                        id, server_half_encrypted, server_half_iv,
                        expires_at, is_expired, is_revoked,
                        client_half_sent, access_attempts
                    FROM key_fragments
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                key_fragment = cursor.fetchone()
                
                if not key_fragment:
                    logger.warning("Key fragment not found", session_id=session_id)
                    return None
                
                # Check expiry
                if key_fragment['is_expired'] or KeyFragmentExpiry.is_expired(key_fragment['expires_at']):
                    logger.warning("Key fragment expired", session_id=session_id)
                    
                    # Update expiry status
                    cursor.execute(
                        "UPDATE key_fragments SET is_expired = TRUE WHERE session_id = %s",
                        (session_id,)
                    )
                    
                    return None
                
                # Check revocation
                if key_fragment['is_revoked']:
                    logger.warning("Key fragment revoked", session_id=session_id)
                    return None
                
                # Decrypt server half
                server_half = SplitKeyManager.decrypt_server_half(
                    bytes(key_fragment['server_half_encrypted']),
                    bytes(key_fragment['server_half_iv'])
                )
                
                # Reassemble full key
                full_key = SplitKeyManager.reassemble_key(server_half, client_half)
                
                # Update access tracking
                cursor.execute(
                    """
                    UPDATE key_fragments
                    SET access_attempts = access_attempts + 1,
                        successful_access_at = %s,
                        accessed_by = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), user_id, session_id)
                )
                
                # Get file metadata
                file_query = """
                    SELECT 
                        id, file_path, original_filename, nonce, tag,
                        file_size_bytes, download_count, max_downloads,
                        is_deleted
                    FROM encrypted_files
                    WHERE session_id = %s
                """
                file_params = [session_id]
                
                # Filter by file_id if provided
                if file_id:
                    file_query += " AND id = %s"
                    file_params.append(file_id)
                else:
                    # Get first file if no specific file requested (backwards compatibility)
                    file_query += " ORDER BY uploaded_at ASC LIMIT 1"
                
                cursor.execute(file_query, file_params)
                
                file_info = cursor.fetchone()
                
                if not file_info:
                    logger.warning("File not found", session_id=session_id, file_id=file_id)
                    return None
                
                if file_info['is_deleted']:
                    logger.warning("File has been deleted", session_id=session_id)
                    return None
                
                # Check download limit
                cursor.execute(
                    "SELECT check_download_limit(%s) as allowed",
                    (session_id,)
                )
                limit_check = cursor.fetchone()
                
                if not limit_check['allowed']:
                    logger.warning("Download limit exceeded", session_id=session_id)
                    return None
            
            logger.info(
                "File access granted",
                session_id=session_id,
                user_id=user_id,
                file_id=file_info['id']
            )
            
            return {
                'session_id': session_id,
                'file_id': file_info['id'],
                'file_path': file_info['file_path'],
                'original_filename': file_info['original_filename'],
                'file_size': file_info['file_size_bytes'],
                'nonce': bytes(file_info['nonce']),
                'tag': bytes(file_info['tag']),
                'session_key': full_key,
                'download_count': file_info['download_count'],
                'max_downloads': file_info['max_downloads']
            }
            
        except Exception as e:
            logger.error("File access failed", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def download_and_decrypt_file(
        session_id: str,
        user_id: str,
        session_key: bytes,
        nonce: bytes,
        tag: bytes,
        file_path: str,
        file_id: str = None  # NEW: File ID to update download count
    ) -> Optional[bytes]:
        """
        Download and decrypt file.
        
        Args:
            session_id: Session UUID
            user_id: Downloading user ID
            session_key: Reassembled session key
            nonce: Encryption nonce
            tag: Authentication tag
            file_path: Path to encrypted file
            file_id: File ID to update download count
            
        Returns:
            bytes: Decrypted file data or None
        """
        try:
            # Read encrypted file
            full_path = FileEncryptionService.ENCRYPTED_FILES_DIR.parent / file_path
            
            if not full_path.exists():
                logger.error("Encrypted file not found on disk", path=str(full_path))
                return None
            
            with open(full_path, 'rb') as f:
                ciphertext = f.read()
            
            logger.info(
                "Read encrypted file",
                session_id=session_id,
                size=len(ciphertext)
            )
            
            # Decrypt using AES-GCM
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            
            aesgcm = AESGCM(session_key)
            ciphertext_with_tag = ciphertext + tag
            
            plaintext = aesgcm.decrypt(nonce, ciphertext_with_tag, None)
            
            # Update download counter
            with db_manager.get_cursor() as cursor:
                if file_id:
                    cursor.execute(
                        """
                        UPDATE encrypted_files
                        SET download_count = download_count + 1,
                            last_downloaded_at = %s,
                            last_downloaded_by = %s
                        WHERE id = %s
                        """,
                        (datetime.now(timezone.utc), user_id, file_id)
                    )
                else:
                    # Fallback: update by session_id (backwards compatibility)
                    cursor.execute(
                        """
                        UPDATE encrypted_files
                        SET download_count = download_count + 1,
                            last_downloaded_at = %s,
                            last_downloaded_by = %s
                        WHERE session_id = %s
                        ORDER BY uploaded_at ASC
                        LIMIT 1
                        """,
                        (datetime.now(timezone.utc), user_id, session_id)
                    )
            
            logger.info(
                "File decrypted successfully",
                session_id=session_id,
                plaintext_size=len(plaintext)
            )
            
            return plaintext
            
        except Exception as e:
            logger.error("File decryption failed", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def revoke_key_fragment(session_id: str, reason: str) -> bool:
        """
        Revoke key fragment to prevent further access.
        
        Args:
            session_id: Session UUID
            reason: Revocation reason
            
        Returns:
            bool: True if revoked
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE key_fragments
                    SET is_revoked = TRUE,
                        revoked_at = %s,
                        revocation_reason = %s
                    WHERE session_id = %s
                    AND is_revoked = FALSE
                    """,
                    (datetime.now(timezone.utc), reason, session_id)
                )
                
                logger.info("Key fragment revoked", session_id=session_id, reason=reason)
                return True
                
        except Exception as e:
            logger.error("Failed to revoke key fragment", error=str(e))
            return False
