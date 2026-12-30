"""
Session management service
Secure session lifecycle with raw PostgreSQL queries
Integrated with cryptographic enforcement
"""

import uuid
import secrets
import json
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import structlog

from app.database.postgres import db_manager
from app.audit.events import AuditLogger
from app.settings import settings
from app.crypto.token_digests import token_digest
from app.transfers.encrypted_files import FileEncryptionService, TransferError, matches_invitation
from app.transfers.invitation_outbox import queue_invitation
from app.transfers.notes import decrypt_note, encrypt_note

logger = structlog.get_logger(__name__)


class SessionService:
    """Session lifecycle management"""

    @staticmethod
    def create_session(sender_id, receiver_email, sender_email, message, expires_hours, files_data):
        session_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        expiry = now + timedelta(hours=expires_hours)
        invitation = secrets.token_urlsafe(32)
        note_key_id = settings.MASTER_KEY_ID if message else None
        note_ciphertext = encrypt_note(session_id, message, note_key_id) if message else None
        paths = []
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """SELECT id FROM users WHERE lower(email) = %s
                       AND is_active AND email_verified""", (receiver_email,)
                )
                receiver = cursor.fetchone()
                if not receiver or receiver["id"] == sender_id:
                    raise TransferError("Choose a different active, verified recipient")
                cursor.execute(
                    """INSERT INTO sessions
                       (session_id, sender_id, receiver_id, receiver_email, sender_email,
                        status, note_ciphertext, note_key_id, approach, created_at, expires_at, metadata)
                       VALUES (%s, %s, %s, %s, %s, 'PENDING', %s, %s, 'oob', %s, %s, %s)""",
                    (session_id, sender_id, receiver["id"], receiver_email, sender_email, note_ciphertext, note_key_id,
                     now, expiry, json.dumps({"invite_token_hash": token_digest(invitation)})),
                )
                files = FileEncryptionService.store_files(
                    cursor, session_id, sender_id, files_data, paths, settings.DEFAULT_MAX_DOWNLOADS,
                )
                queue_invitation(cursor, session_id, invitation)
        except Exception:
            for path in paths:
                path.unlink(missing_ok=True)
            raise
        return {
            "session_id": session_id, "sender_id": sender_id, "receiver_id": receiver["id"],
            "receiver_email": receiver_email, "sender_email": sender_email, "message": message,
            "approach": "oob", "status": "PENDING", "files": files, "file_count": len(files),
            "created_at": now.isoformat(), "expires_at": expiry.isoformat(),
        }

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
                        s.file_size, s.note_ciphertext, s.note_key_id, s.created_at, s.expires_at,
                        s.activated_at, s.suspended_at, s.completed_at,
                        s.suspension_reason,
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
                    'message': decrypt_note(session_id, session['note_ciphertext'], session['note_key_id']),
                    'file_name': session['file_name'],
                    'file_size': session['file_size'],
                    'created_at': session['created_at'].isoformat(),
                    'expires_at': session['expires_at'].isoformat(),
                    'activated_at': session['activated_at'].isoformat() if session['activated_at'] else None,
                    'suspended_at': session['suspended_at'].isoformat() if session['suspended_at'] else None,
                    'completed_at': session['completed_at'].isoformat() if session['completed_at'] else None,
                    'suspension_reason': session['suspension_reason'],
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

                return True

        except Exception as e:
            logger.error("Failed to suspend session", error=str(e), session_id=session_id)
            return False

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
                        s.approach, s.transfer_revoked_at,
                        CASE WHEN s.receiver_id = %s THEN s.note_ciphertext END AS note_ciphertext,
                        CASE WHEN s.receiver_id = %s THEN s.note_key_id END AS note_key_id,
                        (SELECT COUNT(*) FROM encrypted_files f
                         WHERE f.session_id = s.session_id AND NOT f.is_deleted) AS file_count,
                        o.delivered_at, o.attempt_count
                    FROM sessions s
                    LEFT JOIN transfer_email_outbox o ON s.session_id = o.session_id
                    WHERE 1=1
                """
                params = [user_id, user_id]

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

                query += " ORDER BY s.created_at DESC LIMIT 200"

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
                    }

                    if s['note_ciphertext'] is not None:
                        session_data['message'] = decrypt_note(s['session_id'], s['note_ciphertext'], s['note_key_id'])
                    session_data['file_count'] = s['file_count']
                    session_data['revoked'] = s['transfer_revoked_at'] is not None
                    if s['approach'] == 'oob' and s['attempt_count'] is not None:
                        session_data['delivery_status'] = (
                            'sent' if s['delivered_at'] else 'failed' if s['attempt_count'] >= 5 else 'queued'
                        )

                    result.append(session_data)

                return result

        except Exception as e:
            logger.error("Failed to get user sessions", error=str(e))
            return []

    @staticmethod
    def join_session(session_id, receiver_id, key_share):
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                """SELECT session_id, note_ciphertext, note_key_id, status, metadata FROM sessions
                   WHERE session_id = %s AND receiver_id = %s
                     AND status IN ('PENDING', 'ACTIVE') AND expires_at > NOW()
                     AND (approach = 'oob' OR (%s AND approach = 'server'))
                     AND transfer_revoked_at IS NULL
                   FOR UPDATE""", (session_id, receiver_id, settings.APP_ENV not in {"staging", "production"})
            )
            session = cursor.fetchone()
            if not session or not matches_invitation(session["metadata"] or {}, key_share):
                return None
            note = decrypt_note(session_id, session["note_ciphertext"], session["note_key_id"])
            if session["status"] == "PENDING":
                cursor.execute(
                    "UPDATE sessions SET status = 'ACTIVE', activated_at = NOW() WHERE session_id = %s",
                    (session_id,),
                )
        return {"session_id": session_id, "status": "ACTIVE", "message": note}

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
                AuditLogger.record(
                    cursor, 'SESSION_DELETED', 'session', user_id=user_id, resource_id=session_id,
                    ip_address=ip_address, metadata={'administrator': is_admin},
                )

                logger.info(
                    "Session deleted",
                    session_id=session_id,
                    deleted_by=user_id,
                    is_admin=is_admin,
                    reason=reason,
                    ip_address=ip_address
                )

                # === InterceptX Integration: Detach session on delete ===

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
                for row in successful:
                    AuditLogger.record(cursor, 'SESSION_DELETED', 'session', user_id=user_id,
                                       resource_id=row['session_id'], ip_address=ip_address)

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
