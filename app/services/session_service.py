"""
Session management service
Secure session lifecycle with raw PostgreSQL queries
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import structlog

from ..database import db_manager
from ..utils.audit import AuditLogger

logger = structlog.get_logger(__name__)


class SessionService:
    """Session lifecycle management"""
    
    @staticmethod
    def create_session(
        sender_id: str,
        receiver_email: str,
        expires_hours: int = 24,
        file_name: Optional[str] = None,
        file_size: Optional[int] = None,
        encrypted_key: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a new session.
        
        Args:
            sender_id: ID of user creating session
            receiver_email: Email of intended receiver
            expires_hours: Session expiration in hours
            file_name: Name of file being shared
            file_size: Size of file in bytes
            encrypted_key: Encrypted symmetric key for file
            metadata: Additional session metadata
            
        Returns:
            Session details or None if failed
        """
        try:
            # Check if receiver exists
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT id, is_active FROM users WHERE email = %s",
                    (receiver_email,)
                )
                receiver = cursor.fetchone()
                
                if not receiver:
                    logger.warning("Receiver not found", receiver_email=receiver_email)
                    return None
                
                if not receiver['is_active']:
                    logger.warning("Receiver account inactive", receiver_email=receiver_email)
                    return None
                
                receiver_id = receiver['id']
            
            # Prevent self-sessions
            if sender_id == receiver_id:
                logger.warning("Cannot create session with self", sender_id=sender_id)
                return None
            
            # Create session
            with db_manager.get_cursor() as cursor:
                session_id = str(uuid.uuid4())
                now = datetime.now(timezone.utc)
                expires_at = now + timedelta(hours=expires_hours)
                
                cursor.execute(
                    """
                    INSERT INTO sessions (
                        session_id, sender_id, receiver_id, receiver_email,
                        status, file_name, file_size, encrypted_key,
                        created_at, expires_at, metadata
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING 
                        session_id, sender_id, receiver_id, receiver_email,
                        status, file_name, file_size, created_at, expires_at
                    """,
                    (
                        session_id,
                        sender_id,
                        receiver_id,
                        receiver_email,
                        'PENDING',
                        file_name,
                        file_size,
                        encrypted_key,
                        now,
                        expires_at,
                        metadata or {}
                    )
                )
                
                session = cursor.fetchone()
                
                if session:
                    logger.info(
                        "Session created",
                        session_id=session_id,
                        sender_id=sender_id,
                        receiver_email=receiver_email
                    )
                    
                    return {
                        'session_id': session['session_id'],
                        'sender_id': session['sender_id'],
                        'receiver_id': session['receiver_id'],
                        'receiver_email': session['receiver_email'],
                        'status': session['status'],
                        'file_name': session['file_name'],
                        'file_size': session['file_size'],
                        'created_at': session['created_at'].isoformat(),
                        'expires_at': session['expires_at'].isoformat()
                    }
                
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
                        s.file_size, s.created_at, s.expires_at,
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
        Suspend a session (sender only).
        
        Args:
            session_id: Session ID
            user_id: ID of user suspending session
            reason: Reason for suspension
            
        Returns:
            True if suspended, False otherwise
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Check authorization
                cursor.execute(
                    "SELECT sender_id, status FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    logger.warning("Session not found", session_id=session_id)
                    return False
                
                if session['sender_id'] != user_id:
                    logger.warning(
                        "Only sender can suspend session",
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
                
                return True
                
        except Exception as e:
            logger.error("Failed to suspend session", error=str(e), session_id=session_id)
            return False
    
    @staticmethod
    def activate_session(session_id: str, receiver_id: str) -> bool:
        """
        Activate a pending session (receiver only).
        
        Args:
            session_id: Session ID
            receiver_id: ID of receiver activating session
            
        Returns:
            True if activated, False otherwise
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT receiver_id, status FROM sessions WHERE session_id = %s",
                    (session_id,)
                )
                session = cursor.fetchone()
                
                if not session:
                    return False
                
                if session['receiver_id'] != receiver_id:
                    logger.warning("Only receiver can activate session", session_id=session_id)
                    return False
                
                if session['status'] != 'PENDING':
                    logger.warning("Can only activate pending sessions", session_id=session_id)
                    return False
                
                cursor.execute(
                    """
                    UPDATE sessions
                    SET status = 'ACTIVE',
                        activated_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
                
                logger.info("Session activated", session_id=session_id)
                return True
                
        except Exception as e:
            logger.error("Failed to activate session", error=str(e))
            return False
    
    @staticmethod
    def complete_session(session_id: str, user_id: str) -> bool:
        """
        Mark session as completed.
        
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
                
                if session['status'] != 'ACTIVE':
                    return False
                
                cursor.execute(
                    """
                    UPDATE sessions
                    SET status = 'COMPLETED',
                        completed_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
                
                logger.info("Session completed", session_id=session_id)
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
            List of sessions
        """
        try:
            with db_manager.get_cursor() as cursor:
                query = """
                    SELECT 
                        session_id, sender_id, receiver_id, receiver_email,
                        status, file_name, file_size, created_at, expires_at
                    FROM sessions
                    WHERE 1=1
                """
                params = []
                
                if role == 'sender':
                    query += " AND sender_id = %s"
                    params.append(user_id)
                elif role == 'receiver':
                    query += " AND receiver_id = %s"
                    params.append(user_id)
                else:
                    query += " AND (sender_id = %s OR receiver_id = %s)"
                    params.extend([user_id, user_id])
                
                if status:
                    query += " AND status = %s"
                    params.append(status)
                
                query += " ORDER BY created_at DESC"
                
                cursor.execute(query, params)
                sessions = cursor.fetchall()
                
                return [
                    {
                        'session_id': s['session_id'],
                        'sender_id': s['sender_id'],
                        'receiver_id': s['receiver_id'],
                        'receiver_email': s['receiver_email'],
                        'status': s['status'],
                        'file_name': s['file_name'],
                        'file_size': s['file_size'],
                        'created_at': s['created_at'].isoformat(),
                        'expires_at': s['expires_at'].isoformat()
                    }
                    for s in sessions
                ]
                
        except Exception as e:
            logger.error("Failed to get user sessions", error=str(e))
            return []
