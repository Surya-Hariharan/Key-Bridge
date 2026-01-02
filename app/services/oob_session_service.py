"""
Out-of-Band (OOB) Session Service
Implements secure key exchange using DH + OOB key fragment delivery

This service implements a MITM-resistant key exchange protocol:
1. Perform standard Diffie-Hellman key exchange
2. Derive a session key from DH shared secret
3. Split the session key into two fragments
4. Keep one fragment in primary channel (database)
5. Send other fragment via OOB channel (email)
6. Require both fragments + time validity for reconstruction

Even if an attacker performs MITM on DH exchange, they only get one fragment.
Full key reconstruction requires fragments from both trust domains within time window.
"""

import os
import secrets
import base64
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Tuple
import structlog

try:
    from ..database import db_manager
    from ..config.settings import settings
    from .oob_email_service import OOBEmailService
except ImportError:
    from app.database import db_manager
    from app.config.settings import settings
    from app.services.oob_email_service import OOBEmailService

logger = structlog.get_logger(__name__)


class OOBSessionService:
    """
    OOB Session Service implementing split-key protocol
    
    Protocol:
    1. Sender and receiver perform DH key exchange
    2. Both derive same shared secret using DH
    3. Server splits DH-derived key into two fragments
    4. Fragment A: Stored in database (primary channel)
    5. Fragment B: Sent via email (OOB channel)
    6. Both fragments have time expiration
    7. Decryption requires: Fragment A + Fragment B + valid timestamp
    
    Security Properties:
    - MITM on DH only compromises one fragment
    - Email compromise only reveals one fragment
    - Database breach only reveals one fragment
    - Attacker needs both channels + timing
    """
    
    # Fragment expiration times
    FRAGMENT_EXPIRY_MINUTES = 60  # 1 hour for fragment validity
    MAX_RETRY_ATTEMPTS = 3
    
    @staticmethod
    def split_session_key(session_key: bytes) -> Tuple[bytes, bytes]:
        """
        Split a session key into two cryptographically secure fragments.
        
        Args:
            session_key: The DH-derived session key to split
            
        Returns:
            (fragment_a, fragment_b): Two fragments that XOR to session_key
            
        Security:
        - Uses XOR splitting for perfect secrecy
        - Fragment A is random, Fragment B = session_key XOR fragment_a
        - Neither fragment reveals information about session_key
        - Both fragments required for reconstruction
        """
        if not session_key or len(session_key) < 32:
            raise ValueError("Session key must be at least 32 bytes")
        
        # Generate random Fragment A (primary channel)
        fragment_a = secrets.token_bytes(len(session_key))
        
        # Calculate Fragment B (OOB channel) = session_key XOR fragment_a
        fragment_b = bytes(a ^ b for a, b in zip(session_key, fragment_a))
        
        logger.info(
            "Session key split into fragments",
            key_length=len(session_key),
            fragment_a_hash=hashlib.sha256(fragment_a).hexdigest()[:16],
            fragment_b_hash=hashlib.sha256(fragment_b).hexdigest()[:16]
        )
        
        return fragment_a, fragment_b
    
    @staticmethod
    def reconstruct_session_key(fragment_a: bytes, fragment_b: bytes) -> bytes:
        """
        Reconstruct session key from two fragments.
        
        Args:
            fragment_a: Primary channel fragment
            fragment_b: OOB channel fragment
            
        Returns:
            session_key: Reconstructed session key
            
        Raises:
            ValueError: If fragments are invalid or mismatched
        """
        if not fragment_a or not fragment_b:
            raise ValueError("Both fragments required for reconstruction")
        
        if len(fragment_a) != len(fragment_b):
            raise ValueError("Fragment length mismatch")
        
        # Reconstruct: session_key = fragment_a XOR fragment_b
        session_key = bytes(a ^ b for a, b in zip(fragment_a, fragment_b))
        
        logger.info(
            "Session key reconstructed",
            key_length=len(session_key),
            reconstructed_hash=hashlib.sha256(session_key).hexdigest()[:16]
        )
        
        return session_key
    
    @staticmethod
    def create_oob_session(
        session_id: str,
        file_id: str,
        dh_shared_secret: bytes,
        receiver_email: str,
        sender_id: int,
        ip_address: str
    ) -> Dict:
        """
        Create OOB session with split-key protocol.
        
        Process:
        1. Derive session key from DH shared secret
        2. Split session key into two fragments
        3. Store Fragment A in database
        4. Send Fragment B via email
        5. Set expiration time for both fragments
        
        Args:
            session_id: Session identifier
            file_id: Encrypted file identifier
            dh_shared_secret: Shared secret from DH exchange
            receiver_email: Receiver's verified email
            sender_id: Sender user ID
            ip_address: Request IP address
            
        Returns:
            dict: Success status and details
        """
        try:
            # Validate inputs
            if not dh_shared_secret or len(dh_shared_secret) < 32:
                return {
                    'success': False,
                    'error': 'Invalid DH shared secret',
                    'status_code': 400
                }
            
            if not receiver_email or '@' not in receiver_email:
                return {
                    'success': False,
                    'error': 'Invalid receiver email',
                    'status_code': 400
                }
            
            # Step 1: Derive session key from DH shared secret using KDF
            # Use HKDF (HMAC-based Key Derivation Function)
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.kdf.hkdf import HKDF
            
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,  # 256-bit session key
                salt=None,
                info=b'oob-session-key-derivation'
            )
            session_key = hkdf.derive(dh_shared_secret)
            
            logger.info(
                "Session key derived from DH shared secret",
                session_id=session_id,
                key_hash=hashlib.sha256(session_key).hexdigest()[:16]
            )
            
            # Step 2: Split session key into fragments
            fragment_a, fragment_b = OOBSessionService.split_session_key(session_key)
            
            # Step 3: Calculate expiration time
            expiry_time = datetime.now(timezone.utc) + timedelta(
                minutes=OOBSessionService.FRAGMENT_EXPIRY_MINUTES
            )
            
            # Step 4: Store Fragment A in database (primary channel)
            with db_manager.get_cursor() as cursor:
                # Hash Fragment B for verification (don't store plaintext)
                fragment_b_hash = hashlib.sha256(fragment_b).hexdigest()
                
                # Encode Fragment A for storage
                fragment_a_encoded = base64.b64encode(fragment_a).decode('utf-8')
                
                cursor.execute("""
                    INSERT INTO oob_key_fragments (
                        session_id,
                        file_id,
                        fragment_a,
                        fragment_b_hash,
                        oob_sent,
                        expires_at,
                        created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    session_id,
                    file_id,
                    fragment_a_encoded,
                    fragment_b_hash,
                    False,  # Will be set to True after email sent
                    expiry_time,
                    datetime.now(timezone.utc)
                ))
                
                fragment_id = cursor.fetchone()['id']
                
                logger.info(
                    "Fragment A stored in database",
                    session_id=session_id,
                    fragment_id=fragment_id,
                    expires_at=expiry_time.isoformat()
                )
            
            # Step 5: Send Fragment B via OOB email
            fragment_b_encoded = base64.b64encode(fragment_b).decode('utf-8')
            
            email_result = OOBEmailService.send_key_fragment_email(
                receiver_email=receiver_email,
                session_id=session_id,
                key_fragment=fragment_b_encoded,
                expiry_minutes=OOBSessionService.FRAGMENT_EXPIRY_MINUTES
            )
            
            if not email_result['success']:
                # Mark as failed, can retry later
                logger.error(
                    "Failed to send OOB email",
                    session_id=session_id,
                    error=email_result.get('error')
                )
                return {
                    'success': False,
                    'error': f"Failed to send OOB email: {email_result.get('error')}",
                    'status_code': 500
                }
            
            # Mark as sent
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    UPDATE oob_key_fragments
                    SET oob_sent = TRUE, oob_sent_at = %s
                    WHERE id = %s
                """, (datetime.now(timezone.utc), fragment_id))
            
            logger.info(
                "OOB session created successfully",
                session_id=session_id,
                fragment_id=fragment_id,
                receiver_email=receiver_email
            )
            
            return {
                'success': True,
                'fragment_id': fragment_id,
                'expires_at': expiry_time.isoformat(),
                'message': 'OOB session created. Key fragment sent via email.'
            }
            
        except Exception as e:
            logger.error(
                "Failed to create OOB session",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Failed to create OOB session: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def retrieve_and_reconstruct_key(
        session_id: str,
        fragment_b_encoded: str,
        receiver_id: int
    ) -> Dict:
        """
        Retrieve Fragment A and reconstruct session key.
        
        Process:
        1. Validate Fragment B from OOB channel
        2. Retrieve Fragment A from database
        3. Verify both fragments are not expired
        4. Verify Fragment B hash matches stored hash
        5. Reconstruct session key
        6. Mark fragments as used
        
        Args:
            session_id: Session identifier
            fragment_b_encoded: Base64-encoded Fragment B from email
            receiver_id: Receiver user ID
            
        Returns:
            dict: Success status and reconstructed session key
        """
        try:
            # Decode Fragment B
            try:
                fragment_b = base64.b64decode(fragment_b_encoded)
            except Exception as e:
                return {
                    'success': False,
                    'error': 'Invalid Fragment B encoding',
                    'status_code': 400
                }
            
            # Retrieve Fragment A from database
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        id,
                        fragment_a,
                        fragment_b_hash,
                        expires_at,
                        oob_accessed,
                        oob_accessed_at,
                        revoked
                    FROM oob_key_fragments
                    WHERE session_id = %s
                    ORDER BY created_at DESC
                    LIMIT 1
                """, (session_id,))
                
                fragment_record = cursor.fetchone()
                
                if not fragment_record:
                    return {
                        'success': False,
                        'error': 'Session not found or fragments not available',
                        'status_code': 404
                    }
                
                # Check if revoked
                if fragment_record['revoked']:
                    return {
                        'success': False,
                        'error': 'Key fragments have been revoked',
                        'status_code': 403
                    }
                
                # Check expiration
                if fragment_record['expires_at'] < datetime.now(timezone.utc):
                    return {
                        'success': False,
                        'error': 'Key fragments have expired',
                        'status_code': 410
                    }
                
                # Check if already accessed
                if fragment_record['oob_accessed']:
                    return {
                        'success': False,
                        'error': 'Key fragments already used (single-use)',
                        'status_code': 403
                    }
                
                # Verify Fragment B hash
                fragment_b_hash = hashlib.sha256(fragment_b).hexdigest()
                if fragment_b_hash != fragment_record['fragment_b_hash']:
                    logger.warning(
                        "Fragment B hash mismatch",
                        session_id=session_id,
                        expected_hash=fragment_record['fragment_b_hash'][:16],
                        received_hash=fragment_b_hash[:16]
                    )
                    return {
                        'success': False,
                        'error': 'Invalid key fragment (hash mismatch)',
                        'status_code': 403
                    }
                
                # Decode Fragment A
                fragment_a = base64.b64decode(fragment_record['fragment_a'])
                
                # Reconstruct session key
                session_key = OOBSessionService.reconstruct_session_key(
                    fragment_a,
                    fragment_b
                )
                
                # Mark as accessed (single-use)
                cursor.execute("""
                    UPDATE oob_key_fragments
                    SET oob_accessed = TRUE, oob_accessed_at = %s
                    WHERE id = %s
                """, (datetime.now(timezone.utc), fragment_record['id']))
                
                logger.info(
                    "Session key reconstructed successfully",
                    session_id=session_id,
                    fragment_id=fragment_record['id'],
                    receiver_id=receiver_id
                )
                
                return {
                    'success': True,
                    'session_key': session_key,
                    'session_key_b64': base64.b64encode(session_key).decode('utf-8')
                }
                
        except Exception as e:
            logger.error(
                "Failed to retrieve and reconstruct key",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Failed to reconstruct key: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def revoke_fragments(
        session_id: str,
        reason: str,
        revoked_by: int
    ) -> Dict:
        """
        Revoke key fragments for a session.
        
        Args:
            session_id: Session identifier
            reason: Revocation reason
            revoked_by: User ID who revoked
            
        Returns:
            dict: Success status
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    UPDATE oob_key_fragments
                    SET 
                        revoked = TRUE,
                        revoked_at = %s,
                        revocation_reason = %s
                    WHERE session_id = %s AND revoked = FALSE
                    RETURNING id
                """, (datetime.now(timezone.utc), reason, session_id))
                
                revoked = cursor.fetchall()
                
                if not revoked:
                    return {
                        'success': False,
                        'error': 'No active fragments found to revoke',
                        'status_code': 404
                    }
                
                logger.info(
                    "Key fragments revoked",
                    session_id=session_id,
                    count=len(revoked),
                    reason=reason,
                    revoked_by=revoked_by
                )
                
                return {
                    'success': True,
                    'revoked_count': len(revoked),
                    'message': f'Revoked {len(revoked)} key fragment(s)'
                }
                
        except Exception as e:
            logger.error(
                "Failed to revoke fragments",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Failed to revoke fragments: {str(e)}',
                'status_code': 500
            }
