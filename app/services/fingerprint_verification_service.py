"""
Fingerprint Verification Service (Novelty MITM Detection)

Implements lightweight MITM detection through session-bound fingerprints.

Core Principle:
    Instead of authenticating identities upfront, we verify the correctness 
    of the derived shared key using a short, session-bound fingerprint that
    humans or devices can compare out-of-band.

Fingerprint Derivation:
    FP = Truncate(HMAC-SHA256(K, Nonce_A || Nonce_B || Session_ID || Algorithm_ID))

Security Properties:
    - K (shared secret): MITM cannot force Alice and Bob to have same K
    - Nonces: Prevent replay attacks, ensure fingerprint uniqueness per session
    - Session ID: Binds fingerprint to this conversation
    - Algorithm ID: Prevents downgrade/cross-protocol attacks
    - Truncation: Makes it human-usable (6 characters)

What This Achieves:
    - Does NOT prevent MITM setup
    - DOES detect MITM presence with high probability
    - Forces session abort before sensitive data exchange

This is called "active attack detectability", not absolute prevention.
"""

import os
import secrets
import base64
import hashlib
import hmac
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Tuple
import structlog

try:
    from ..database import db_manager
    from ..config.settings import settings
    from .interceptx_bridge import verify_fingerprint as ix_verify_fingerprint
except ImportError:
    from app.database import db_manager
    from app.config.settings import settings
    from app.services.interceptx_bridge import verify_fingerprint as ix_verify_fingerprint

logger = structlog.get_logger(__name__)

# Algorithm identifier - prevents cross-protocol attacks
ALGORITHM_ID = "KeyBridge-v1"

# Fingerprint expiry time (minutes)
FINGERPRINT_EXPIRY_MINUTES = 30

# Fingerprint length (characters)
FINGERPRINT_LENGTH = 6


class FingerprintVerificationService:
    """
    Fingerprint Verification Service for Novelty MITM Detection
    
    This service implements a lightweight verification layer that makes
    MITM attacks detectable with high probability, without certificates,
    PKI, or heavy cryptographic operations.
    
    The novelty lies in:
    - Combining session-bound fingerprints
    - Explicit truncation for usability
    - Positioning as lightweight MITM risk-reduction layer
    - Keeping it decoupled from identity infrastructure
    
    Cost: O(1) cryptographic overhead, minimal bandwidth, minimal user effort
    """
    
    @staticmethod
    def generate_nonce() -> bytes:
        """Generate a cryptographically secure 16-byte nonce."""
        return secrets.token_bytes(16)
    
    @staticmethod
    def compute_fingerprint(
        shared_secret: bytes,
        nonce_sender: bytes,
        nonce_receiver: bytes,
        session_id: str,
        algorithm_id: str = ALGORITHM_ID
    ) -> str:
        """
        Compute session-bound fingerprint from DH shared secret.
        
        Formula:
            FP = Truncate(HMAC-SHA256(K, Nonce_A || Nonce_B || Session_ID || Algorithm_ID))
        
        Args:
            shared_secret: The DH shared secret K (32 bytes)
            nonce_sender: Sender's nonce (16 bytes)
            nonce_receiver: Receiver's nonce (16 bytes)
            session_id: Unique session identifier
            algorithm_id: Protocol version identifier
        
        Returns:
            6-character uppercase alphanumeric fingerprint
        
        Security:
            - HMAC-SHA256 provides cryptographic binding
            - Truncation trades collision resistance for usability
            - ~2 billion combinations (36^6) - sufficient for detection
        """
        if len(shared_secret) < 32:
            raise ValueError("Shared secret must be at least 32 bytes")
        
        # Construct the message to authenticate
        # Format: nonce_sender || nonce_receiver || session_id || algorithm_id
        message = (
            nonce_sender +
            nonce_receiver +
            session_id.encode('utf-8') +
            algorithm_id.encode('utf-8')
        )
        
        # Compute HMAC-SHA256 with shared secret as key
        hmac_digest = hmac.new(
            key=shared_secret,
            msg=message,
            digestmod=hashlib.sha256
        ).digest()
        
        # Truncate to 6 uppercase alphanumeric characters
        # Use first 4 bytes (32 bits) for ~4 billion combinations
        # Convert to base36 (0-9, A-Z) for human readability
        fingerprint_int = int.from_bytes(hmac_digest[:4], byteorder='big')
        
        # Base36 encoding (uppercase alphanumeric)
        chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        fingerprint = ""
        for _ in range(FINGERPRINT_LENGTH):
            fingerprint = chars[fingerprint_int % 36] + fingerprint
            fingerprint_int //= 36
        
        logger.info(
            "Fingerprint computed",
            fingerprint=fingerprint,
            session_id=session_id[:8] + "...",
            algorithm_id=algorithm_id
        )
        
        return fingerprint
    
    @staticmethod
    def initiate_fingerprint_session(
        session_id: str,
        dh_shared_secret: bytes,
        sender_id: int
    ) -> Dict:
        """
        Initiate fingerprint verification for a session (sender side).
        
        Process:
        1. Generate sender nonce (Nonce_A)
        2. Store in database with pending status
        3. Return nonce for sender to include in DH parameters
        
        Args:
            session_id: Session identifier
            dh_shared_secret: Shared secret from DH exchange
            sender_id: Sender user ID
        
        Returns:
            dict: Contains nonce_sender and instructions
        """
        try:
            if not dh_shared_secret or len(dh_shared_secret) < 32:
                return {
                    'success': False,
                    'error': 'Invalid DH shared secret (must be 32+ bytes)',
                    'status_code': 400
                }
            
            # Step 1: Generate sender nonce
            nonce_sender = FingerprintVerificationService.generate_nonce()
            nonce_sender_b64 = base64.b64encode(nonce_sender).decode('utf-8')
            
            # Step 2: Calculate expiration
            expires_at = datetime.now(timezone.utc) + timedelta(
                minutes=FINGERPRINT_EXPIRY_MINUTES
            )
            
            # Step 3: Store in database (fingerprint computed when receiver joins)
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO fingerprint_verifications (
                        session_id,
                        fingerprint,
                        nonce_sender,
                        algorithm_id,
                        expires_at,
                        created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (session_id) DO UPDATE SET
                        nonce_sender = EXCLUDED.nonce_sender,
                        algorithm_id = EXCLUDED.algorithm_id,
                        expires_at = EXCLUDED.expires_at,
                        sender_verified = FALSE,
                        receiver_verified = FALSE,
                        verification_complete = FALSE,
                        mitm_detected = FALSE
                    RETURNING id
                """, (
                    session_id,
                    "PENDING",  # Will be computed when receiver joins
                    nonce_sender_b64,
                    ALGORITHM_ID,
                    expires_at,
                    datetime.now(timezone.utc)
                ))
                
                fp_id = cursor.fetchone()['id']
            
            logger.info(
                "Fingerprint session initiated",
                session_id=session_id,
                fp_id=fp_id,
                expires_at=expires_at.isoformat()
            )
            
            return {
                'success': True,
                'fp_id': fp_id,
                'nonce_sender': nonce_sender_b64,
                'algorithm_id': ALGORITHM_ID,
                'expires_at': expires_at.isoformat(),
                'message': 'Fingerprint session initiated. Waiting for receiver to join.'
            }
            
        except Exception as e:
            logger.error(
                "Failed to initiate fingerprint session",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Failed to initiate fingerprint session: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def generate_fingerprint_for_verification(
        session_id: str,
        dh_shared_secret: bytes,
        user_id: int,
        is_sender: bool
    ) -> Dict:
        """
        Generate fingerprint for user verification.
        
        Process for sender:
        1. Retrieve sender nonce from DB
        2. If receiver hasn't joined, fingerprint is PENDING
        3. If receiver joined, compute and return fingerprint
        
        Process for receiver:
        1. Generate receiver nonce (Nonce_B)
        2. Compute fingerprint using both nonces
        3. Update database with computed fingerprint
        4. Return fingerprint for OOB verification
        
        Args:
            session_id: Session identifier
            dh_shared_secret: Shared secret from DH exchange
            user_id: User ID requesting fingerprint
            is_sender: True if user is sender, False if receiver
        
        Returns:
            dict: Contains fingerprint or status
        """
        try:
            if not dh_shared_secret or len(dh_shared_secret) < 32:
                return {
                    'success': False,
                    'error': 'Invalid DH shared secret',
                    'status_code': 400
                }
            
            with db_manager.get_cursor() as cursor:
                # Get current fingerprint verification record
                cursor.execute("""
                    SELECT 
                        id, fingerprint, nonce_sender, nonce_receiver,
                        algorithm_id, sender_verified, receiver_verified,
                        verification_complete, expires_at
                    FROM fingerprint_verifications
                    WHERE session_id = %s
                """, (session_id,))
                
                fp_record = cursor.fetchone()
                
                if not fp_record:
                    return {
                        'success': False,
                        'error': 'Fingerprint session not found. Sender must initiate first.',
                        'status_code': 404
                    }
                
                # Check expiration
                if fp_record['expires_at'] < datetime.now(timezone.utc):
                    return {
                        'success': False,
                        'error': 'Fingerprint session has expired',
                        'status_code': 410
                    }
                
                nonce_sender = base64.b64decode(fp_record['nonce_sender'])
                algorithm_id = fp_record['algorithm_id']
                
                if is_sender:
                    # Sender requesting fingerprint
                    if not fp_record['nonce_receiver']:
                        # Receiver hasn't joined yet
                        return {
                            'success': True,
                            'fingerprint': None,
                            'status': 'WAITING_FOR_RECEIVER',
                            'message': 'Waiting for receiver to join and generate their nonce.',
                            'sender_verified': fp_record['sender_verified'],
                            'receiver_verified': fp_record['receiver_verified']
                        }
                    
                    # Both nonces available, compute fingerprint
                    nonce_receiver = base64.b64decode(fp_record['nonce_receiver'])
                    fingerprint = FingerprintVerificationService.compute_fingerprint(
                        shared_secret=dh_shared_secret,
                        nonce_sender=nonce_sender,
                        nonce_receiver=nonce_receiver,
                        session_id=session_id,
                        algorithm_id=algorithm_id
                    )
                    
                    return {
                        'success': True,
                        'fingerprint': fingerprint,
                        'status': 'READY_FOR_VERIFICATION',
                        'message': 'Compare this fingerprint with receiver via out-of-band channel (phone, in-person).',
                        'sender_verified': fp_record['sender_verified'],
                        'receiver_verified': fp_record['receiver_verified'],
                        'algorithm_id': algorithm_id,
                        'instructions': [
                            '1. Contact the receiver through a separate channel (phone call, video chat, in-person)',
                            '2. Both read the fingerprint aloud',
                            '3. If they match, click "Confirm Match"',
                            '4. If they differ, a MITM attack may be in progress - abort the session!'
                        ]
                    }
                    
                else:
                    # Receiver requesting fingerprint
                    if fp_record['nonce_receiver']:
                        # Nonce already generated, just compute fingerprint
                        nonce_receiver = base64.b64decode(fp_record['nonce_receiver'])
                    else:
                        # Generate receiver nonce
                        nonce_receiver = FingerprintVerificationService.generate_nonce()
                        nonce_receiver_b64 = base64.b64encode(nonce_receiver).decode('utf-8')
                        
                        # Store receiver nonce
                        cursor.execute("""
                            UPDATE fingerprint_verifications
                            SET nonce_receiver = %s
                            WHERE session_id = %s
                        """, (nonce_receiver_b64, session_id))
                    
                    # Compute fingerprint
                    fingerprint = FingerprintVerificationService.compute_fingerprint(
                        shared_secret=dh_shared_secret,
                        nonce_sender=nonce_sender,
                        nonce_receiver=nonce_receiver,
                        session_id=session_id,
                        algorithm_id=algorithm_id
                    )
                    
                    # Update stored fingerprint
                    cursor.execute("""
                        UPDATE fingerprint_verifications
                        SET fingerprint = %s
                        WHERE session_id = %s
                    """, (fingerprint, session_id))
                    
                    logger.info(
                        "Fingerprint generated for receiver",
                        session_id=session_id,
                        fingerprint=fingerprint
                    )
                    
                    return {
                        'success': True,
                        'fingerprint': fingerprint,
                        'status': 'READY_FOR_VERIFICATION',
                        'message': 'Compare this fingerprint with sender via out-of-band channel.',
                        'sender_verified': fp_record['sender_verified'],
                        'receiver_verified': fp_record['receiver_verified'],
                        'algorithm_id': algorithm_id,
                        'instructions': [
                            '1. Contact the sender through a separate channel (phone call, video chat, in-person)',
                            '2. Both read the fingerprint aloud',
                            '3. If they match, click "Confirm Match"',
                            '4. If they differ, a MITM attack may be in progress - abort the session!'
                        ]
                    }
                    
        except Exception as e:
            logger.error(
                "Failed to generate fingerprint",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Failed to generate fingerprint: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def verify_fingerprint(
        session_id: str,
        user_fingerprint: str,
        user_id: int,
        is_sender: bool
    ) -> Dict:
        """
        Verify user's fingerprint confirmation.
        
        Process:
        1. User reads fingerprint from other party (OOB)
        2. User enters fingerprint they received
        3. Compare with stored fingerprint
        4. Match = no MITM detected, Mismatch = MITM detected!
        
        Args:
            session_id: Session identifier
            user_fingerprint: Fingerprint entered by user (from OOB channel)
            user_id: User ID performing verification
            is_sender: True if sender verifying, False if receiver
        
        Returns:
            dict: Verification result with MITM detection status
        """
        try:
            # Normalize fingerprint (uppercase, no spaces)
            user_fingerprint = user_fingerprint.upper().replace(" ", "").strip()
            
            if len(user_fingerprint) != FINGERPRINT_LENGTH:
                return {
                    'success': False,
                    'error': f'Fingerprint must be {FINGERPRINT_LENGTH} characters',
                    'status_code': 400
                }
            
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        id, fingerprint, sender_verified, receiver_verified,
                        verification_complete, expires_at, mitm_detected
                    FROM fingerprint_verifications
                    WHERE session_id = %s
                """, (session_id,))
                
                fp_record = cursor.fetchone()
                
                if not fp_record:
                    return {
                        'success': False,
                        'error': 'Fingerprint session not found',
                        'status_code': 404
                    }
                
                # Check expiration
                if fp_record['expires_at'] < datetime.now(timezone.utc):
                    return {
                        'success': False,
                        'error': 'Fingerprint session has expired',
                        'status_code': 410
                    }
                
                # Check if already complete
                if fp_record['verification_complete']:
                    return {
                        'success': True,
                        'already_verified': True,
                        'verification_result': 'MATCHED' if not fp_record['mitm_detected'] else 'MISMATCHED',
                        'mitm_detected': fp_record['mitm_detected'],
                        'message': 'Verification already completed.'
                    }
                
                stored_fingerprint = fp_record['fingerprint']
                
                if stored_fingerprint == 'PENDING':
                    return {
                        'success': False,
                        'error': 'Fingerprint not yet generated. Both parties must generate first.',
                        'status_code': 400
                    }
                
                # Compare fingerprints
                fingerprints_match = (user_fingerprint == stored_fingerprint)
                
                # Update verification status and get updated record in one query
                now = datetime.now(timezone.utc)
                
                if is_sender:
                    cursor.execute("""
                        UPDATE fingerprint_verifications
                        SET sender_verified = TRUE,
                            sender_verified_at = %s
                        WHERE session_id = %s
                        RETURNING sender_verified, receiver_verified
                    """, (now, session_id))
                else:
                    cursor.execute("""
                        UPDATE fingerprint_verifications
                        SET receiver_verified = TRUE,
                            receiver_verified_at = %s
                        WHERE session_id = %s
                        RETURNING sender_verified, receiver_verified
                    """, (now, session_id))
                
                updated_record = cursor.fetchone()
                
                both_verified = (
                    updated_record['sender_verified'] and 
                    updated_record['receiver_verified']
                )
                
                if not fingerprints_match:
                    # MITM DETECTED!
                    cursor.execute("""
                        UPDATE fingerprint_verifications
                        SET mitm_detected = TRUE,
                            mitm_detected_at = %s,
                            verification_complete = TRUE,
                            verification_result = 'MISMATCHED'
                        WHERE session_id = %s
                    """, (now, session_id))
                    
                    # Also update session status
                    cursor.execute("""
                        UPDATE sessions
                        SET status = 'SUSPENDED',
                            suspension_reason = 'MITM_DETECTED'
                        WHERE session_id = %s
                    """, (session_id,))
                    
                    logger.warning(
                        "MITM ATTACK DETECTED - Fingerprint mismatch!",
                        session_id=session_id,
                        user_id=user_id,
                        is_sender=is_sender,
                        user_entered=user_fingerprint,
                        stored=stored_fingerprint
                    )
                    
                    # === InterceptX: Feed MITM mismatch to monitoring ===
                    try:
                        ix_verify_fingerprint(session_id, user_fingerprint)
                    except Exception:
                        pass  # Non-fatal
                    
                    return {
                        'success': True,
                        'fingerprint_match': False,
                        'mitm_detected': True,
                        'verification_result': 'MISMATCHED',
                        'message': '🚨 SECURITY ALERT: Fingerprint mismatch detected! This indicates a possible Man-in-the-Middle attack. Session has been suspended for safety.',
                        'action_taken': 'SESSION_SUSPENDED',
                        'security_recommendation': 'Do NOT proceed with this session. Attempt to establish a new session through a verified channel.'
                    }
                
                elif both_verified:
                    # Both parties verified and fingerprints match - SUCCESS!
                    cursor.execute("""
                        UPDATE fingerprint_verifications
                        SET verification_complete = TRUE,
                            verification_result = 'MATCHED'
                        WHERE session_id = %s
                    """, (session_id,))
                    
                    logger.info(
                        "Fingerprint verification successful - No MITM detected",
                        session_id=session_id,
                        both_verified=True
                    )
                    
                    # === InterceptX: Feed successful verification ===
                    try:
                        ix_verify_fingerprint(session_id, stored_fingerprint)
                    except Exception:
                        pass  # Non-fatal
                    
                    return {
                        'success': True,
                        'fingerprint_match': True,
                        'mitm_detected': False,
                        'verification_result': 'MATCHED',
                        'both_verified': True,
                        'message': '✅ Fingerprint verification successful! No MITM attack detected. The key exchange is secure.',
                        'security_status': 'VERIFIED_SECURE'
                    }
                
                else:
                    # This party verified, waiting for other party
                    return {
                        'success': True,
                        'fingerprint_match': True,
                        'mitm_detected': False,
                        'verification_result': 'PARTIAL',
                        'both_verified': False,
                        'sender_verified': updated_record['sender_verified'],
                        'receiver_verified': updated_record['receiver_verified'],
                        'message': f'Your fingerprint verified successfully. Waiting for {"receiver" if is_sender else "sender"} to verify.',
                        'security_status': 'PENDING_VERIFICATION'
                    }
                    
        except Exception as e:
            logger.error(
                "Fingerprint verification failed",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Fingerprint verification failed: {str(e)}',
                'status_code': 500
            }
    
    @staticmethod
    def get_verification_status(session_id: str) -> Dict:
        """
        Get current verification status for a session.
        
        Returns:
            dict: Current status including verification state and MITM detection
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        fingerprint,
                        nonce_sender IS NOT NULL as has_sender_nonce,
                        nonce_receiver IS NOT NULL as has_receiver_nonce,
                        algorithm_id,
                        sender_verified,
                        sender_verified_at,
                        receiver_verified,
                        receiver_verified_at,
                        verification_complete,
                        verification_result,
                        mitm_detected,
                        mitm_detected_at,
                        expires_at,
                        created_at
                    FROM fingerprint_verifications
                    WHERE session_id = %s
                """, (session_id,))
                
                fp_record = cursor.fetchone()
                
                if not fp_record:
                    return {
                        'success': False,
                        'error': 'Fingerprint verification not found',
                        'status_code': 404
                    }
                
                # Determine current status
                if fp_record['mitm_detected']:
                    status = 'MITM_DETECTED'
                elif fp_record['verification_complete']:
                    status = 'VERIFIED_SECURE'
                elif fp_record['sender_verified'] and fp_record['receiver_verified']:
                    status = 'BOTH_VERIFIED'
                elif fp_record['sender_verified'] or fp_record['receiver_verified']:
                    status = 'PARTIAL_VERIFICATION'
                elif fp_record['has_receiver_nonce']:
                    status = 'READY_FOR_VERIFICATION'
                elif fp_record['has_sender_nonce']:
                    status = 'WAITING_FOR_RECEIVER'
                else:
                    status = 'INITIALIZING'
                
                # Check if expired
                is_expired = fp_record['expires_at'] < datetime.now(timezone.utc)
                if is_expired and not fp_record['verification_complete']:
                    status = 'EXPIRED'
                
                return {
                    'success': True,
                    'session_id': session_id,
                    'status': status,
                    'fingerprint': fp_record['fingerprint'] if fp_record['fingerprint'] != 'PENDING' else None,
                    'algorithm_id': fp_record['algorithm_id'],
                    'sender_verified': fp_record['sender_verified'],
                    'sender_verified_at': fp_record['sender_verified_at'].isoformat() if fp_record['sender_verified_at'] else None,
                    'receiver_verified': fp_record['receiver_verified'],
                    'receiver_verified_at': fp_record['receiver_verified_at'].isoformat() if fp_record['receiver_verified_at'] else None,
                    'verification_complete': fp_record['verification_complete'],
                    'verification_result': fp_record['verification_result'],
                    'mitm_detected': fp_record['mitm_detected'],
                    'mitm_detected_at': fp_record['mitm_detected_at'].isoformat() if fp_record['mitm_detected_at'] else None,
                    'expires_at': fp_record['expires_at'].isoformat(),
                    'is_expired': is_expired
                }
                
        except Exception as e:
            logger.error(
                "Failed to get verification status",
                session_id=session_id,
                error=str(e),
                exc_info=True
            )
            return {
                'success': False,
                'error': f'Failed to get verification status: {str(e)}',
                'status_code': 500
            }
