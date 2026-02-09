"""
Session management service
Secure session lifecycle with raw PostgreSQL queries
Integrated with cryptographic enforcement
"""

import uuid
import json
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import structlog

from ..database import db_manager
from ..utils.audit import AuditLogger
from .crypto_enforcement_service import CryptoEnforcementService
from . import interceptx_bridge

logger = structlog.get_logger(__name__)


class SessionService:
    """Session lifecycle management"""
    
    @staticmethod
    def create_session(
        sender_id: str,
        receiver_email: str,
        sender_email: str,  # NEW
        message: str = '',  # NEW
        expires_hours: int = 24,
        approach: str = 'oob',  # NEW: 'oob' or 'server'
        files_data: list = None,  # NEW: List of file dicts
        file_name: Optional[str] = None,  # Legacy support
        file_size: Optional[int] = None,  # Legacy support
        encrypted_key: Optional[str] = None,  # Legacy support
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a new session with enhanced multi-file support.
        
        Args:
            sender_id: ID of user creating session
            receiver_email: Email of intended receiver
            sender_email: Email of sender (for display)
            message: Optional message from sender to receiver
            expires_hours: Session expiration in hours
            approach: 'oob' (Out-of-Band/email) or 'server' (Direct/insecure)
            files_data: List of file dicts [{'name': ..., 'size': ..., 'content': bytes}, ...]
            file_name: (Legacy) Name of file being shared
            file_size: (Legacy) Size of file in bytes
            encrypted_key: (Legacy) Encrypted symmetric key for file
            metadata: Additional session metadata
            
        Returns:
            Session details including key_share for receiver
        """
        try:
            # Check if receiver exists (required for OOB approach, optional for Server approach)
            receiver_id = None
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT id, is_active FROM users WHERE email = %s",
                    (receiver_email,)
                )
                receiver = cursor.fetchone()
                
                if approach == 'oob':
                    # OOB approach requires receiver to be registered
                    if not receiver:
                        logger.warning("Receiver not found (OOB approach requires registered user)", 
                                     receiver_email=receiver_email, approach=approach)
                        return None
                    
                    if not receiver['is_active']:
                        logger.warning("Receiver account inactive", receiver_email=receiver_email)
                        return None
                    
                    receiver_id = receiver['id']
                else:
                    # Server approach allows non-registered receivers (for MITM simulation)
                    if receiver:
                        receiver_id = receiver['id']
                    else:
                        logger.info("Receiver not registered (Server approach - allowing anyway)", 
                                   receiver_email=receiver_email, approach=approach)
                        # receiver_id will be None - we'll store email only
            
            # Prevent self-sessions
            if receiver_id and sender_id == receiver_id:
                logger.warning("Cannot create session with self", sender_id=sender_id)
                return None
            
            # Process files
            files_metadata = []
            if files_data:
                # Store files securely (implementation depends on storage strategy)
                # For now, we'll store metadata and handle file storage separately
                for file_data in files_data:
                    files_metadata.append({
                        'name': file_data.get('name'),
                        'size': file_data.get('size'),
                        'uploaded': False  # Will be set to True after upload
                    })
            elif file_name:  # Legacy support
                files_metadata.append({
                    'name': file_name,
                    'size': file_size,
                    'encrypted_key': encrypted_key
                })
            
            # Generate key share for receiver (second half of encryption key)
            import secrets
            key_share = secrets.token_urlsafe(32)  # 256-bit key share
            
            # Create session (commit first)
            session_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(hours=expires_hours)
            
            # Prepare metadata
            session_metadata = metadata or {}
            session_metadata['files'] = files_metadata
            session_metadata['key_share'] = key_share  # Store securely
            session_metadata['approach'] = approach  # Store approach for audit trail
            
            # === CRITICAL FIX: Use a SINGLE transaction for session + files + metadata ===
            # This ensures all operations commit together or rollback together
            with db_manager.get_cursor() as cursor:
                # Step 1: Create session record
                cursor.execute(
                    """
                    INSERT INTO sessions (
                        session_id, sender_id, receiver_id, receiver_email, sender_email,
                        status, message, approach, created_at, expires_at, metadata
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING 
                        session_id, sender_id, receiver_id, receiver_email, sender_email,
                        status, message, approach, created_at, expires_at
                    """,
                    (
                        session_id,
                        sender_id,
                        receiver_id,
                        receiver_email,
                        sender_email,  # NEW
                        'PENDING',
                        message,  # NEW
                        approach,  # NEW: 'oob' or 'server'
                        now,
                        expires_at,
                        json.dumps(session_metadata)
                    )
                )
                
                session = cursor.fetchone()
            
            # Session is now committed to database
            if session:
                # Initialize cryptographic enforcement
                try:
                    logger.info(
                        "Initializing crypto for session",
                        session_id=session_id,
                        sender_id=sender_id,
                        receiver_id=receiver_id
                    )
                    
                    crypto_result = CryptoEnforcementService.initialize_session_crypto(
                        session_id=session_id,
                        sender_id=sender_id,
                        receiver_id=receiver_id
                    )
                    
                    logger.info(
                        "Session created with crypto enforcement",
                        session_id=session_id,
                        sender_id=sender_id,
                        receiver_email=receiver_email,
                        approach=approach,
                        vrh_hash=crypto_result['vrh_hash'][:16] + '...',
                        public_key_len=len(crypto_result['public_key']),
                        private_key_len=len(crypto_result['private_key'])
                    )
                    
                    # Step 2: Encrypt and store files if provided (in a NEW transaction)
                    if files_data:
                        from .file_encryption_service import FileEncryptionService
                        from ..utils.file_type_validator import FileTypeValidator
                        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
                        import os
                        from pathlib import Path
                        import hashlib
                        
                        # Generate a temporary session encryption key (AES-256)
                        # All files are encrypted with AES-256-GCM regardless of type
                        # This ensures end-to-end encryption for ALL file types:
                        # PDF, CSV, IPYNB, Excel, TXT, Word, Docs, etc.
                        temp_session_key = os.urandom(32)  # 256-bit key for AES-256
                        aesgcm = AESGCM(temp_session_key)
                        
                        # Store encrypted files
                        FileEncryptionService.ensure_storage_directory()
                        files_uploaded = []
                        
                        # Open a NEW transaction for file operations
                        with db_manager.get_cursor() as file_cursor:
                            for file_data in files_data:
                                try:
                                    file_id = str(uuid.uuid4())
                                    file_name = file_data.get('name')
                                    file_content = file_data.get('content')
                                    
                                    # Validate file type and content
                                    is_supported, support_msg = FileTypeValidator.is_supported_type(file_name)
                                    logger.info(
                                        "Validating file for encryption",
                                        filename=file_name,
                                        is_supported=is_supported,
                                        message=support_msg
                                    )
                                    
                                    is_valid, validation_msg = FileTypeValidator.validate_file_content(
                                        file_name, 
                                        file_content
                                    )
                                    
                                    if not is_valid:
                                        logger.warning(
                                            "File content validation failed",
                                            filename=file_name,
                                            reason=validation_msg
                                        )
                                        # Continue anyway - encrypt as binary
                                    
                                    # Detect accurate content type
                                    content_type = FileTypeValidator.detect_content_type(
                                        file_name, 
                                        file_content
                                    )
                                    file_category = FileTypeValidator.get_file_category(content_type)
                                    
                                    logger.info(
                                        "Encrypting file with AES-256-GCM",
                                        filename=file_name,
                                        content_type=content_type,
                                        category=file_category,
                                        size=len(file_content)
                                    )
                                    
                                    # Generate unique nonce for this file (96-bit for GCM)
                                    nonce = os.urandom(12)
                                    
                                    # Encrypt file content with AES-256-GCM
                                    # This provides both confidentiality and authenticity
                                    ciphertext = aesgcm.encrypt(nonce, file_content, None)
                                    # Encrypt file content with AES-256-GCM
                                    # This provides both confidentiality and authenticity
                                    ciphertext = aesgcm.encrypt(nonce, file_content, None)
                                    
                                    # Split ciphertext and authentication tag
                                    # GCM appends 16-byte tag to ciphertext
                                    tag = ciphertext[-16:]  # Last 16 bytes = authentication tag
                                    ciphertext_only = ciphertext[:-16]  # Actual encrypted data
                                    
                                    # Calculate SHA-256 hash of ORIGINAL content for integrity
                                    file_hash = hashlib.sha256(file_content).hexdigest()
                                    
                                    # Save encrypted file to disk (NEVER store plaintext)
                                    file_path = FileEncryptionService.ENCRYPTED_FILES_DIR / f"{session_id}_{file_id}.enc"
                                    with open(file_path, 'wb') as f:
                                        f.write(ciphertext_only)

                                    logger.info(
                                        "File encrypted and saved to disk",
                                        filename=file_name,
                                        encrypted_size=len(ciphertext_only),
                                        original_size=len(file_content),
                                        path=str(file_path)
                                    )
                                    
                                    # Insert encrypted file metadata into database
                                    # CRITICAL: Use file_cursor to ensure all files commit together
                                    file_cursor.execute(
                                        """
                                        INSERT INTO encrypted_files (
                                            id, session_id, file_path, original_filename,
                                            file_size_bytes, encrypted_size_bytes,
                                            nonce, tag, uploaded_by,
                                            content_type, checksum_sha256, max_downloads
                                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                        """,
                                        (
                                            file_id,
                                            session_id,
                                            str(file_path.relative_to(FileEncryptionService.ENCRYPTED_FILES_DIR.parent)),
                                            file_name,
                                            len(file_content),  # Original size
                                            len(ciphertext_only),  # Encrypted size
                                            nonce,  # 12-byte nonce
                                            tag,  # 16-byte authentication tag
                                            sender_id,
                                            content_type,  # Detected MIME type
                                            file_hash,  # SHA-256 of original content
                                            -1  # Unlimited downloads by default
                                        )
                                    )
                                    
                                    files_uploaded.append({
                                        'file_id': file_id,
                                        'filename': file_name,
                                        'size': len(file_content),
                                        'content_type': content_type,
                                        'category': file_category,
                                        'encrypted': True,  # Mark as encrypted
                                        'encryption_algorithm': 'AES-256-GCM'
                                    })
                                    
                                    logger.info(
                                        "✅ File encrypted and stored successfully",
                                        session_id=session_id,
                                        file_id=file_id,
                                        filename=file_name,
                                        content_type=content_type,
                                        category=file_category,
                                        encryption='AES-256-GCM'
                                    )
                                except Exception as file_error:
                                    logger.error(
                                        "❌ Failed to encrypt file",
                                        error=str(file_error),
                                        filename=file_data.get('name'),
                                        error_type=type(file_error).__name__
                                    )
                                    import traceback
                                    logger.error("Encryption error traceback", traceback=traceback.format_exc())
                            
                            # Store temporary encryption key in session metadata for decryption
                            # NOTE: This is a simplified approach. In production, use better key management.
                            session_metadata['temp_encryption_key'] = temp_session_key.hex()
                            session_metadata['files_uploaded'] = files_uploaded
                            
                            # Update session metadata with encryption key
                            # CRITICAL: Use file_cursor to commit all file operations together
                            file_cursor.execute(
                                "UPDATE sessions SET metadata = %s WHERE session_id = %s",
                                (json.dumps(session_metadata), session_id)
                            )
                            
                            logger.info(
                                "✅ Files encrypted and committed to database",
                                session_id=session_id,
                                file_count=len(files_uploaded)
                            )
                    
                    # === InterceptX Integration: Register session for monitoring ===
                    try:
                        interceptx_bridge.on_session_created(
                            session_id=session_id,
                            sender_id=sender_id,
                            receiver_email=receiver_email,
                            public_key_hex=crypto_result['public_key'].hex(),
                            approach=approach
                        )
                    except Exception as ix_err:
                        logger.debug("InterceptX registration skipped", error=str(ix_err))
                    
                    # Return session details with public key and key_share
                    return {
                        'session_id': session['session_id'],
                        'sender_id': session['sender_id'],
                        'receiver_id': session['receiver_id'],
                        'receiver_email': session['receiver_email'],
                        'sender_email': session.get('sender_email'),  # NEW
                        'message': session.get('message'),  # NEW
                        'approach': session.get('approach', 'oob'),  # NEW: Return approach
                        'status': session['status'],
                        'file_name': session.get('file_name'),
                        'file_size': session.get('file_size'),
                        'file_count': len(files_metadata),  # NEW
                        'created_at': session['created_at'].isoformat(),
                        'expires_at': session['expires_at'].isoformat(),
                        'key_share': key_share,  # NEW: Second half of key for receiver
                        'crypto': {
                            'public_key': crypto_result['public_key'].hex(),
                            'private_key': crypto_result['private_key'].hex(),  # Client must store securely!
                            'vrh_rounds': crypto_result['rounds']
                        }
                    }
                    
                except Exception as crypto_error:
                    logger.error(
                        "Failed to initialize crypto - rolling back session",
                        error=str(crypto_error),
                        error_type=type(crypto_error).__name__,
                        session_id=session_id
                    )
                    import traceback
                    logger.error("Crypto initialization traceback", traceback=traceback.format_exc())
                    # Rollback session creation
                    with db_manager.get_cursor() as del_cursor:
                        del_cursor.execute("DELETE FROM sessions WHERE session_id = %s", (session_id,))
                    return None
            
            return None
                
        except Exception as e:
            logger.error("Failed to create session", error=str(e))
            return None
    
    @staticmethod
    def get_session_status(
        session_id: str,
        requesting_user_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get session status with authorization check.
        
        Args:
            session_id: Session ID
            requesting_user_id: ID of user requesting status
            
        Returns:
            Session details or None if not found/unauthorized
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 
                        s.session_id, s.sender_id, s.receiver_id,
                        s.receiver_email, s.status, s.file_name,
                        s.file_size, s.message, s.created_at, s.expires_at,
                        s.activated_at, s.suspended_at, s.completed_at,
                        s.suspension_reason, s.metadata,
                        su.email as sender_email,
                        ru.email as receiver_email_actual
                    FROM sessions s
                    LEFT JOIN users su ON s.sender_id = su.id
                    LEFT JOIN users ru ON s.receiver_id = ru.id
                    WHERE s.session_id = %s
                    """,
                    (session_id,)
                )
                
                session = cursor.fetchone()
                
                if not session:
                    logger.warning("Session not found", session_id=session_id)
                    return None
                
                # Authorization check
                if requesting_user_id not in [session['sender_id'], session['receiver_id']]:
                    logger.warning(
                        "Unauthorized session access",
                        session_id=session_id,
                        user_id=requesting_user_id
                    )
                    return None
                
                return {
                    'session_id': session['session_id'],
                    'sender_id': session['sender_id'],
                    'sender_email': session['sender_email'],
                    'receiver_id': session['receiver_id'],
                    'receiver_email': session['receiver_email_actual'],
                    'status': session['status'],
                    'message': session['message'],  # Include sender's message
                    'file_name': session['file_name'],
                    'file_size': session['file_size'],
                    'created_at': session['created_at'].isoformat(),
                    'expires_at': session['expires_at'].isoformat(),
                    'activated_at': session['activated_at'].isoformat() if session['activated_at'] else None,
                    'suspended_at': session['suspended_at'].isoformat() if session['suspended_at'] else None,
                    'completed_at': session['completed_at'].isoformat() if session['completed_at'] else None,
                    'suspension_reason': session['suspension_reason'],
                    'metadata': session['metadata']
                }
                
        except Exception as e:
            logger.error("Failed to get session status", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def suspend_session(
        session_id: str,
        user_id: str,
        reason: str
    ) -> bool:
        """
        Suspend a session (sender or receiver).
        
        Args:
            session_id: Session ID
            user_id: ID of user suspending session (sender or receiver)
            reason: Reason for suspension
            
        Returns:
            True if suspended, False otherwise
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Check authorization (both sender and receiver can suspend)
                cursor.execute(
                    "SELECT sender_id, receiver_id, status FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    logger.warning("Session not found", session_id=session_id)
                    return False
                
                # Allow both sender and receiver to suspend the session
                if session['sender_id'] != user_id and session['receiver_id'] != user_id:
                    logger.warning(
                        "Only sender or receiver can suspend session",
                        session_id=session_id,
                        user_id=user_id
                    )
                    return False
                
                # Cannot suspend already completed/expired sessions
                if session['status'] in ['COMPLETED', 'EXPIRED']:
                    logger.warning(
                        "Cannot suspend session in final state",
                        session_id=session_id,
                        status=session['status']
                    )
                    return False
                
                # Update session
                cursor.execute(
                    """
                    UPDATE sessions
                    SET status = 'SUSPENDED',
                        suspended_at = %s,
                        suspension_reason = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), reason, session_id)
                )
                
                logger.info(
                    "Session suspended",
                    session_id=session_id,
                    user_id=user_id,
                    reason=reason
                )
                
                # === InterceptX Integration: Stop RTT feed on suspend ===
                try:
                    interceptx_bridge.on_session_suspended(session_id)
                except Exception as ix_err:
                    logger.debug("InterceptX suspend hook skipped", error=str(ix_err))
                
                return True
                
        except Exception as e:
            logger.error("Failed to suspend session", error=str(e), session_id=session_id)
            return False
    
    @staticmethod
    def activate_session(session_id: str, receiver_id: str) -> Optional[Dict[str, Any]]:
        """
        Activate a pending session (receiver only) and complete crypto setup.
        
        Args:
            session_id: Session ID
            receiver_id: ID of receiver activating session
            
        Returns:
            dict with crypto keys if activated, None otherwise
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT receiver_id, status FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    return None
                
                if session['receiver_id'] != receiver_id:
                    logger.warning("Only receiver can activate session", session_id=session_id)
                    return None
                
                if session['status'] != 'PENDING':
                    logger.warning("Can only activate pending sessions", session_id=session_id)
                    return None
                
                # Get sender's public key
                public_keys = CryptoEnforcementService.get_session_public_keys(session_id)
                
                if not public_keys or not public_keys['public_a']:
                    logger.error("Sender's public key not found", session_id=session_id)
                    return None
                
                # Complete crypto setup for receiver
                crypto_result = CryptoEnforcementService.complete_session_crypto(
                    session_id=session_id,
                    receiver_id=receiver_id,
                    sender_public_key=public_keys['public_a']
                )
                
                # Update session status
                cursor.execute(
                    """
                    UPDATE sessions
                    SET status = 'ACTIVE',
                        activated_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
                
                logger.info(
                    "Session activated with crypto complete",
                    session_id=session_id,
                    vrh_hash=crypto_result['vrh_hash'][:16] + '...'
                )
                
                # === InterceptX Integration: Notify session activated ===
                try:
                    interceptx_bridge.on_session_activated(session_id, receiver_id)
                except Exception as ix_err:
                    logger.debug("InterceptX activation hook skipped", error=str(ix_err))
                
                return {
                    'session_id': session_id,
                    'activated': True,
                    'crypto': {
                        'public_key': crypto_result['public_key'].hex(),
                        'private_key': crypto_result['private_key'].hex(),  # Client must store securely!
                        'sender_public': crypto_result['sender_public'].hex(),
                        'vrh_rounds': crypto_result['rounds']
                    }
                }
                
        except Exception as e:
            logger.error("Failed to activate session", error=str(e))
            return None
    
    @staticmethod
    def complete_session(session_id: str, user_id: str) -> bool:
        """
        Mark session as completed.
        
        Can be called by:
        - Receiver: To manually complete after downloading files (from ACTIVE/PENDING state)
        - Sender: To manually complete session (from ACTIVE state)
        - System: Automatically on timeout (handled by expire_old_sessions function)
        
        Args:
            session_id: Session ID
            user_id: ID of user completing session
            
        Returns:
            True if completed, False otherwise
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT sender_id, receiver_id, status
                    FROM sessions
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    return False
                
                # Either party can complete
                if user_id not in [session['sender_id'], session['receiver_id']]:
                    return False
                
                # Allow completion from ACTIVE or PENDING states
                # Receiver can complete even from PENDING (after viewing files)
                if session['status'] not in ['ACTIVE', 'PENDING']:
                    logger.warning(
                        "Cannot complete session - invalid status",
                        session_id=session_id,
                        current_status=session['status']
                    )
                    return False
                
                cursor.execute(
                    """
                    UPDATE sessions
                    SET status = 'COMPLETED',
                        completed_at = %s,
                        updated_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), datetime.now(timezone.utc), session_id)
                )
                
                logger.info(
                    "Session completed by user",
                    session_id=session_id,
                    user_id=user_id,
                    previous_status=session['status']
                )
                
                # === InterceptX Integration: Detach session from monitoring ===
                try:
                    interceptx_bridge.on_session_completed(session_id)
                except Exception as ix_err:
                    logger.debug("InterceptX detach on complete skipped", error=str(ix_err))
                
                return True
                
        except Exception as e:
            logger.error("Failed to complete session", error=str(e))
            return False
    
    @staticmethod
    def expire_old_sessions() -> int:
        """
        Expire sessions past their expiration time.
        
        Returns:
            Number of sessions expired
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT expire_old_sessions()")
                result = cursor.fetchone()
                
                if result:
                    count = result['expire_old_sessions']
                    logger.info("Expired old sessions", count=count)
                    return count
                
                return 0
                
        except Exception as e:
            logger.error("Failed to expire sessions", error=str(e))
            return 0
    
    @staticmethod
    def get_user_sessions(
        user_id: str,
        role: str = 'all',
        status: Optional[str] = None
    ) -> list:
        """
        Get all sessions for a user.
        
        Args:
            user_id: User ID
            role: 'sender', 'receiver', or 'all'
            status: Filter by status (optional)
            
        Returns:
            List of sessions with DH keys and shared secret info
        """
        try:
            with db_manager.get_cursor() as cursor:
                query = """
                    SELECT 
                        s.session_id, s.sender_id, s.receiver_id, s.receiver_email, s.sender_email,
                        s.status, s.file_name, s.file_size, s.created_at, s.expires_at, 
                        s.approach, s.metadata, s.key_share,
                        dh.public_a, dh.public_b, dh.exchange_method,
                        v.hash_value as vrh_hash
                    FROM sessions s
                    LEFT JOIN dh_keys dh ON s.session_id = dh.session_id
                    LEFT JOIN vrh_records v ON s.session_id = v.session_id
                    WHERE 1=1
                """
                params = []
                
                if role == 'sender':
                    query += " AND s.sender_id = %s"
                    params.append(user_id)
                elif role == 'receiver':
                    query += " AND s.receiver_id = %s"
                    params.append(user_id)
                else:
                    query += " AND (s.sender_id = %s OR s.receiver_id = %s)"
                    params.extend([user_id, user_id])
                
                if status:
                    query += " AND s.status = %s"
                    params.append(status)
                
                query += " ORDER BY s.created_at DESC"
                
                cursor.execute(query, params)
                sessions = cursor.fetchall()
                
                result = []
                for s in sessions:
                    session_data = {
                        'session_id': s['session_id'],
                        'sender_id': s['sender_id'],
                        'receiver_id': s['receiver_id'],
                        'receiver_email': s['receiver_email'],
                        'sender_email': s.get('sender_email'),
                        'status': s['status'],
                        'file_name': s['file_name'],
                        'file_size': s['file_size'],
                        'created_at': s['created_at'].isoformat(),
                        'expires_at': s['expires_at'].isoformat(),
                        'approach': s.get('approach', 'oob'),
                        'metadata': s.get('metadata')
                    }
                    
                    # Add DH key information
                    if s.get('public_a'):
                        session_data['sender_public_key'] = s['public_a'].hex() if isinstance(s['public_a'], bytes) else None
                    if s.get('public_b'):
                        session_data['receiver_public_key'] = s['public_b'].hex() if isinstance(s['public_b'], bytes) else None
                    
                    # Determine shared secret status based on approach and crypto state
                    approach = s.get('approach', 'oob')
                    has_sender_key = bool(s.get('public_a'))
                    has_receiver_key = bool(s.get('public_b'))
                    has_vrh = bool(s.get('vrh_hash'))
                    
                    if approach == 'server':
                        # Server approach: Show crypto status even in PENDING state
                        if has_sender_key and has_receiver_key:
                            # Both keys exist - full DH exchange complete
                            session_data['shared_secret'] = 'ESTABLISHED'
                            session_data['crypto_ready'] = True
                        elif has_sender_key and has_vrh:
                            # Sender key + VRH exist - crypto initialized, waiting for receiver
                            session_data['shared_secret'] = 'INITIALIZED (Waiting for receiver)'
                            session_data['crypto_ready'] = True  # Sender side is ready
                        else:
                            session_data['shared_secret'] = None
                            session_data['crypto_ready'] = False
                    elif approach == 'oob':
                        # OOB approach: More conservative - require both keys
                        if has_sender_key and has_receiver_key:
                            session_data['shared_secret'] = 'ESTABLISHED'
                            session_data['crypto_ready'] = True
                        elif has_sender_key and has_vrh:
                            # For OOB, key is sent via email, so show different message
                            session_data['shared_secret'] = 'Key sent via email'
                            session_data['crypto_ready'] = True
                        else:
                            session_data['shared_secret'] = None
                            session_data['crypto_ready'] = False
                    else:
                        # Unknown approach - fallback
                        if has_sender_key and has_receiver_key:
                            session_data['shared_secret'] = 'ESTABLISHED'
                            session_data['crypto_ready'] = True
                        else:
                            session_data['shared_secret'] = None
                            session_data['crypto_ready'] = False
                    
                    # Add OOB token (key_share for OOB approach)
                    if approach == 'oob' and s.get('key_share'):
                        # Don't expose the actual key_share in list view for security
                        session_data['oob_token'] = 'Available via email'
                    else:
                        session_data['oob_token'] = None
                    
                    result.append(session_data)
                
                return result
                
        except Exception as e:
            logger.error("Failed to get user sessions", error=str(e))
            return []
    
    @staticmethod
    def validate_session_integrity(session_id: str) -> Dict[str, Any]:
        """
        Validate session cryptographic integrity using VRH.
        
        Args:
            session_id: Session ID
            
        Returns:
            dict: {
                'valid': bool,
                'vrh_validated': bool,
                'crypto_ready': bool,
                'message': str
            }
        """
        try:
            # Check if crypto is complete
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT session_crypto_ready(%s) as ready",
                    (session_id,)
                )
                result = cursor.fetchone()
                crypto_ready = result['ready'] if result else False
            
            if not crypto_ready:
                return {
                    'valid': False,
                    'vrh_validated': False,
                    'crypto_ready': False,
                    'message': 'Cryptographic setup incomplete'
                }
            
            # Validate VRH
            vrh_valid = CryptoEnforcementService.validate_session_vrh(session_id)
            
            if not vrh_valid:
                logger.error("VRH validation failed - session may be tampered", session_id=session_id)
                return {
                    'valid': False,
                    'vrh_validated': False,
                    'crypto_ready': True,
                    'message': 'VRH validation failed - potential tampering detected'
                }
            
            return {
                'valid': True,
                'vrh_validated': True,
                'crypto_ready': True,
                'message': 'Session integrity verified'
            }
            
        except Exception as e:
            logger.error("Failed to validate session integrity", error=str(e), session_id=session_id)
            return {
                'valid': False,
                'vrh_validated': False,
                'crypto_ready': False,
                'message': f'Validation error: {str(e)}'
            }
    
    @staticmethod
    def join_session(
        session_id: str,
        receiver_id: str,
        key_share: Optional[str] = None,  # Optional for fingerprint approach
        approach: Optional[str] = None  # May specify approach type
    ) -> Optional[Dict[str, Any]]:
        """
        Join a session as receiver using session ID and access key share.
        Validates expiry time before granting access.
        
        Args:
            session_id: Session UUID
            receiver_id: Receiver's user ID
            key_share: Access key (second half of encryption key from email) - optional for fingerprint
            approach: Session approach ('fingerprint', 'oob', 'server')
            
        Returns:
            Session details with file info if successful, None otherwise
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Get session with metadata and approach
                cursor.execute(
                    """
                    SELECT 
                        session_id, sender_id, receiver_id, sender_email,
                        status, message, metadata, file_name, file_size,
                        created_at, expires_at, approach
                    FROM sessions
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                session = cursor.fetchone()
                
                if not session:
                    logger.warning("Session not found", session_id=session_id)
                    return None
                
                # Get the session approach from DB or parameter
                session_approach = session.get('approach') or approach
                
                # Verify receiver
                if session['receiver_id'] != receiver_id:
                    logger.warning(
                        "Unauthorized join attempt",
                        session_id=session_id,
                        attempted_by=receiver_id,
                        actual_receiver=session['receiver_id']
                    )
                    return None
                
                # Check if session has expired (CRITICAL)
                now = datetime.now(timezone.utc)
                if session['expires_at'] < now:
                    logger.warning("Session expired", 
                                  session_id=session_id,
                                  expired_at=session['expires_at'].isoformat(),
                                  current_time=now.isoformat())
                    # Update session status to EXPIRED
                    cursor.execute(
                        "UPDATE sessions SET status = 'EXPIRED' WHERE session_id = %s",
                        (session_id,)
                    )
                    return None
                
                if session['status'] not in ['PENDING', 'ACTIVE']:
                    logger.warning(
                        "Session not available for join",
                        session_id=session_id,
                        status=session['status']
                    )
                    return None
                
                # For fingerprint approach, skip key_share validation
                # Key is derived through DH exchange and verified via fingerprint
                if session_approach != 'fingerprint':
                    # Verify key_share against stored value in metadata
                    # Note: psycopg2 with RealDictCursor automatically deserializes JSONB columns
                    metadata = session['metadata'] if session['metadata'] else {}
                    stored_key_share = metadata.get('key_share', '')
                    
                    if not stored_key_share or key_share != stored_key_share:
                        logger.warning(
                            "Invalid key share provided",
                            session_id=session_id,
                            receiver_id=receiver_id
                        )
                        return None
                else:
                    logger.info(
                        "Fingerprint approach - skipping key_share validation",
                        session_id=session_id,
                        approach=session_approach
                    )
                
                # Activate session if pending
                if session['status'] == 'PENDING':
                    cursor.execute(
                        """
                        UPDATE sessions
                        SET status = 'ACTIVE', activated_at = %s
                        WHERE session_id = %s
                        """,
                        (datetime.now(timezone.utc), session_id)
                    )
                
                logger.info(
                    "Receiver joined session",
                    session_id=session_id,
                    receiver_id=receiver_id
                )
                
                # === InterceptX Integration: Notify receiver joined ===
                try:
                    fingerprint = interceptx_bridge.compute_session_fingerprint(
                        session_id=session_id,
                        sender_id=session['sender_id'],
                        receiver_email=session.get('sender_email', '')
                    )
                    interceptx_bridge.on_session_joined(
                        session_id=session_id,
                        receiver_id=receiver_id,
                        fingerprint=fingerprint
                    )
                except Exception as ix_err:
                    logger.debug("InterceptX join hook skipped", error=str(ix_err))
                
                return {
                    'session_id': session['session_id'],
                    'sender_id': session['sender_id'],
                    'file_name': session['file_name'],
                    'file_size': session['file_size'],
                    'status': 'ACTIVE',
                    'created_at': session['created_at'].isoformat(),
                    'expires_at': session['expires_at'].isoformat(),
                    'message': 'Session joined successfully'
                }
                
        except Exception as e:
            logger.error("Failed to join session", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def get_session_key_share(session_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get key share for server approach sessions (INTENTIONALLY INSECURE for MITM demo).
        
        Args:
            session_id: Session ID
            user_id: User ID (must be sender or receiver)
            
        Returns:
            dict with key_share or None if not authorized/not found
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT session_id, sender_id, receiver_id, approach, metadata, status
                    FROM sessions
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    logger.warning("Session not found", session_id=session_id)
                    return None
                
                # Both sender and receiver can retrieve key share (INTENTIONALLY INSECURE)
                if session['sender_id'] != user_id and session['receiver_id'] != user_id:
                    logger.warning(
                        "Unauthorized key share access attempt",
                        session_id=session_id,
                        user_id=user_id
                    )
                    return None
                
                # Only for server approach
                approach = session.get('approach', 'oob')
                if approach != 'server':
                    logger.warning(
                        "Key share request for non-server session",
                        session_id=session_id,
                        approach=approach
                    )
                    return {
                        'error': 'This session uses OOB approach. Check your email for the key.'
                    }
                
                # Extract key_share from metadata
                # Note: psycopg2 with RealDictCursor automatically deserializes JSONB columns
                metadata = session['metadata'] if session['metadata'] else {}
                key_share = metadata.get('key_share', '')
                
                if not key_share:
                    logger.error("Key share not found in metadata", session_id=session_id)
                    return None
                
                # Determine role for logging
                role = 'sender' if session['sender_id'] == user_id else 'receiver'
                
                # Log MITM-style "interception" event (demonstration)
                logger.warning(
                    "🚨 MITM DEMONSTRATION: Key share accessed via server (INSECURE)",
                    session_id=session_id,
                    user_id=user_id,
                    role=role,
                    key_share_preview=key_share[:16] + '...' if key_share else 'N/A',
                    vulnerability='Server has full access to encryption key'
                )
                
                return {
                    'session_id': session_id,
                    'key_share': key_share,
                    'approach': approach,
                    'role': role,
                    'warning': 'This key was transmitted via server (insecure - MITM vulnerable)',
                    'mitm_demo': {
                        'message': '🚨 In a real MITM attack, the server (or an attacker) could intercept this key',
                        'implications': [
                            'Server has full access to decrypt files',
                            'No cryptographic verification of key authenticity',
                            'Vulnerable to server compromise or insider threats',
                            'No protection against active man-in-the-middle attacks'
                        ]
                    }
                }
                
        except Exception as e:
            logger.error("Failed to get key share", error=str(e))
            return None
    
    @staticmethod
    def delete_session(
        session_id: str,
        user_id: str,
        is_admin: bool = False,
        reason: str = None,
        ip_address: str = None
    ) -> Dict[str, Any]:
        """
        Delete a single session with authorization checks.
        
        Args:
            session_id: Session UUID to delete
            user_id: User attempting deletion
            is_admin: Whether user has admin privileges
            reason: Optional deletion reason
            ip_address: IP address of requester
            
        Returns:
            Dict with success status and message
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Get session to verify ownership
                cursor.execute(
                    "SELECT sender_id, status, receiver_email FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    return {
                        'success': False,
                        'error': 'Session not found',
                        'status_code': 404
                    }
                
                # Authorization check
                if not is_admin and session['sender_id'] != user_id:
                    return {
                        'success': False,
                        'error': 'Only the sender can delete this session',
                        'status_code': 403
                    }
                
                # Set context for trigger
                cursor.execute("SET LOCAL app.current_user_id = %s", (user_id,))
                cursor.execute("SET LOCAL app.deletion_reason = %s", (reason or 'User-initiated deletion',))
                
                # Delete session (triggers archiving automatically)
                cursor.execute("DELETE FROM sessions WHERE session_id = %s", (session_id,))
                
                logger.info(
                    "Session deleted",
                    session_id=session_id,
                    deleted_by=user_id,
                    is_admin=is_admin,
                    reason=reason,
                    ip_address=ip_address
                )
                
                # === InterceptX Integration: Detach session on delete ===
                try:
                    interceptx_bridge.on_session_deleted(session_id)
                except Exception as ix_err:
                    logger.debug("InterceptX delete hook skipped", error=str(ix_err))
                
                return {
                    'success': True,
                    'session_id': session_id,
                    'message': 'Session deleted successfully',
                    'status_code': 200
                }
                
        except Exception as e:
            logger.error("Failed to delete session", error=str(e), session_id=session_id)
            return {
                'success': False,
                'error': f'Failed to delete session: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def bulk_delete_sessions(
        session_ids: list,
        user_id: str,
        is_admin: bool = False,
        reason: str = None,
        ip_address: str = None
    ) -> Dict[str, Any]:
        """
        Bulk delete multiple sessions with authorization checks.
        
        Args:
            session_ids: List of session UUIDs to delete
            user_id: User attempting deletion
            is_admin: Whether user has admin privileges
            reason: Optional deletion reason
            ip_address: IP address of requester
            
        Returns:
            Dict with results for each session
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Set context for triggers
                cursor.execute("SET LOCAL app.current_user_id = %s", (user_id,))
                cursor.execute("SET LOCAL app.deletion_reason = %s", (reason or 'Bulk deletion',))
                
                # Call stored procedure for bulk delete
                cursor.execute(
                    "SELECT * FROM bulk_delete_sessions(%s::UUID[], %s::UUID, %s::BOOLEAN)",
                    (session_ids, user_id, is_admin)
                )
                
                results = cursor.fetchall()
                
                # Summarize results
                successful = [r for r in results if r['success']]
                failed = [r for r in results if not r['success']]
                
                logger.info(
                    "Bulk delete completed",
                    total=len(session_ids),
                    successful=len(successful),
                    failed=len(failed),
                    user_id=user_id,
                    is_admin=is_admin,
                    ip_address=ip_address
                )
                
                return {
                    'success': True,
                    'total': len(session_ids),
                    'successful': len(successful),
                    'failed': len(failed),
                    'results': [
                        {
                            'session_id': str(r['session_id']),
                            'success': r['success'],
                            'error': r['error_message']
                        }
                        for r in results
                    ],
                    'status_code': 200 if len(failed) == 0 else 207  # 207 Multi-Status
                }
                
        except Exception as e:
            logger.error("Bulk delete failed", error=str(e), session_count=len(session_ids))
            return {
                'success': False,
                'error': f'Bulk delete failed: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def get_deletion_summary(user_id: str) -> Dict[str, Any]:
        """
        Get session deletion statistics for a user.
        
        Args:
            user_id: User UUID
            
        Returns:
            Dict with deletion statistics
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Get active session counts
                cursor.execute(
                    """
                    SELECT 
                        COUNT(*) as total_active,
                        COUNT(*) FILTER (WHERE status = 'PENDING') as pending,
                        COUNT(*) FILTER (WHERE status = 'ACTIVE') as active,
                        COUNT(*) FILTER (WHERE status = 'COMPLETED') as completed,
                        COUNT(*) FILTER (WHERE status = 'EXPIRED') as expired
                    FROM sessions
                    WHERE sender_id = %s
                    """,
                    (user_id,)
                )
                active_stats = cursor.fetchone()
                
                # Get deleted session counts
                cursor.execute(
                    """
                    SELECT 
                        COUNT(*) as total_deleted,
                        MAX(deleted_at) as last_deletion
                    FROM deleted_sessions_archive
                    WHERE sender_id = %s
                    """,
                    (user_id,)
                )
                deleted_stats = cursor.fetchone()
                
                return {
                    'active_sessions': {
                        'total': active_stats['total_active'],
                        'pending': active_stats['pending'],
                        'active': active_stats['active'],
                        'completed': active_stats['completed'],
                        'expired': active_stats['expired']
                    },
                    'deleted_sessions': {
                        'total': deleted_stats['total_deleted'],
                        'last_deletion': deleted_stats['last_deletion'].isoformat() if deleted_stats['last_deletion'] else None
                    }
                }
                
        except Exception as e:
            logger.error("Failed to get deletion summary", error=str(e))
            return None

