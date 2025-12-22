"""
Diffie-Hellman Key Exchange Service
Handles secure and insecure key exchange modes
"""

import structlog
from datetime import datetime, timezone
from typing import Optional, Dict
import base64
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import db_manager
from app.workers.email_worker import send_dh_public_key_email
from app.services.audit_logger import AuditLogger

# Import DH functions
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'src'))
from dh.dh_keygen import generate_keypair

logger = structlog.get_logger(__name__)


class DHKeyExchangeService:
    """Service for handling DH key exchange with secure/insecure modes"""
    
    @staticmethod
    def initiate_key_exchange(
        session_id: str,
        user_id: str,
        receiver_email: str,
        send_via_email: bool = False
    ) -> Dict[str, any]:
        """
        Initiate DH key exchange for sender.
        
        Args:
            session_id: Session ID
            user_id: User ID (sender)
            receiver_email: Receiver's email address
            send_via_email: If True, send public key via email (secure mode)
        
        Returns:
            dict: {
                'public_key': Public key (base64 encoded),
                'private_key': Private key (base64 encoded) - client must store this!
                'exchange_method': 'SECURE_EMAIL' or 'INSECURE',
                'email_sent': bool (only if send_via_email=True)
            }
        """
        try:
            # Generate DH keypair
            private_key_bytes, public_key_bytes = generate_keypair()
            
            # Encode for transport
            public_key_b64 = base64.b64encode(public_key_bytes).decode('utf-8')
            private_key_b64 = base64.b64encode(private_key_bytes).decode('utf-8')
            
            # Determine exchange method
            exchange_method = 'SECURE_EMAIL' if send_via_email else 'INSECURE'
            
            # Store public key in database
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO dh_keys (session_id, public_a, exchange_method)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (session_id) 
                    DO UPDATE SET 
                        public_a = EXCLUDED.public_a,
                        exchange_method = EXCLUDED.exchange_method,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (session_id, public_key_bytes, exchange_method)
                )
            
            # Send email if secure mode
            email_sent = False
            if send_via_email:
                try:
                    email_sent = send_dh_public_key_email(
                        receiver_email=receiver_email,
                        session_id=session_id,
                        public_key_b64=public_key_b64,
                        sender_email=None  # Can be added if needed
                    )
                except Exception as e:
                    logger.error("Failed to send DH public key email", error=str(e))
                    email_sent = False
            
            # Log the exchange
            AuditLogger.log_event(
                action='DH_KEY_EXCHANGE_INITIATED',
                resource_type='dh_keys',
                user_id=user_id,
                session_id=session_id,
                ip_address=None,
                user_agent=None,
                metadata={
                    'exchange_method': exchange_method,
                    'email_sent': email_sent if send_via_email else None
                }
            )
            
            logger.info(
                "DH key exchange initiated",
                session_id=session_id,
                exchange_method=exchange_method,
                email_sent=email_sent
            )
            
            return {
                'public_key': public_key_b64,
                'private_key': private_key_b64,
                'exchange_method': exchange_method,
                'email_sent': email_sent if send_via_email else None
            }
            
        except Exception as e:
            logger.error("DH key exchange initiation failed", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def complete_key_exchange(
        session_id: str,
        user_id: str,
        public_key_b64: str
    ) -> Dict[str, any]:
        """
        Complete DH key exchange for receiver (adds public_b).
        
        Args:
            session_id: Session ID
            user_id: User ID (receiver)
            public_key_b64: Receiver's public key (base64 encoded)
        
        Returns:
            dict: {
                'public_key_a': Sender's public key (base64),
                'exchange_method': 'SECURE_EMAIL' or 'INSECURE',
                'success': bool
            }
        """
        try:
            # Decode public key
            public_key_bytes = base64.b64decode(public_key_b64)
            
            if len(public_key_bytes) != 32:
                logger.error("Invalid public key length", length=len(public_key_bytes))
                return None
            
            # Update database with receiver's public key
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE dh_keys
                    SET public_b = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE session_id = %s
                    RETURNING public_a, exchange_method
                    """,
                    (public_key_bytes, session_id)
                )
                
                result = cursor.fetchone()
                
                if not result:
                    logger.error("DH keys record not found", session_id=session_id)
                    return None
                
                public_a_bytes = result['public_a']
                exchange_method = result['exchange_method']
            
            # Encode sender's public key for return
            public_a_b64 = base64.b64encode(public_a_bytes).decode('utf-8')
            
            # Log completion
            AuditLogger.log_event(
                action='DH_KEY_EXCHANGE_COMPLETED',
                resource_type='dh_keys',
                user_id=user_id,
                session_id=session_id,
                ip_address=None,
                user_agent=None,
                metadata={
                    'exchange_method': exchange_method
                }
            )
            
            logger.info(
                "DH key exchange completed",
                session_id=session_id,
                exchange_method=exchange_method
            )
            
            return {
                'public_key_a': public_a_b64,
                'exchange_method': exchange_method,
                'success': True
            }
            
        except Exception as e:
            logger.error("DH key exchange completion failed", error=str(e), session_id=session_id)
            return None
    
    @staticmethod
    def get_exchange_security_status(session_id: str) -> Optional[Dict]:
        """
        Get security status of key exchange for a session.
        
        Returns:
            dict: {
                'exchange_method': 'SECURE_EMAIL' or 'INSECURE',
                'risk_level': 'Low Risk' or 'High Risk (MITM Possible)',
                'keys_complete': bool
            }
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 
                        exchange_method,
                        (public_a IS NOT NULL) as has_public_a,
                        (public_b IS NOT NULL) as has_public_b,
                        CASE 
                            WHEN exchange_method = 'SECURE_EMAIL' THEN 'Low Risk'
                            WHEN exchange_method = 'INSECURE' THEN 'High Risk (MITM Possible)'
                            ELSE 'Unknown'
                        END as risk_level
                    FROM dh_keys
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                
                result = cursor.fetchone()
                
                if not result:
                    return None
                
                return {
                    'exchange_method': result['exchange_method'],
                    'risk_level': result['risk_level'],
                    'keys_complete': result['has_public_a'] and result['has_public_b']
                }
        
        except Exception as e:
            logger.error("Failed to get exchange security status", error=str(e))
            return None
