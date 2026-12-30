"""Persist and deliver transfer invitations without storing recoverable plaintext codes."""
import os
from uuid import UUID

from app.settings import settings
from app.infrastructure.postgres import db_manager
from app.notifications.smtp import send_session_invite_email
from app.transfers.storage import FileEncryptionService


def queue_invitation(cursor, session_id, invitation):
    nonce = os.urandom(12)
    cipher = FileEncryptionService.wrapping_cipher()
    envelope = nonce + cipher.encrypt(nonce, invitation.encode(), UUID(session_id).bytes)
    cursor.execute(
        """INSERT INTO transfer_email_outbox (session_id, invitation_envelope, wrapping_key_id)
           VALUES (%s, %s, %s)""", (session_id, envelope, settings.MASTER_KEY_ID)
    )


def deliver_invitation(session_id):
    with db_manager.get_cursor() as cursor:
        cursor.execute(
            """SELECT o.invitation_envelope, o.wrapping_key_id, s.sender_email, s.receiver_email,
                      s.message, s.expires_at,
                      (SELECT COUNT(*) FROM encrypted_files WHERE session_id = s.session_id) AS file_count
               FROM transfer_email_outbox o JOIN sessions s ON s.session_id = o.session_id
               WHERE o.session_id = %s AND o.invitation_envelope IS NOT NULL
                 AND o.next_attempt_at <= NOW() AND o.attempt_count < 5
                 AND s.expires_at > NOW() AND s.status = 'PENDING' AND s.transfer_revoked_at IS NULL
               FOR UPDATE OF o SKIP LOCKED""", (session_id,)
        )
        row = cursor.fetchone()
        if not row:
            return False
        envelope = bytes(row["invitation_envelope"])
        cipher = FileEncryptionService.wrapping_cipher(row['wrapping_key_id'])
        code = cipher.decrypt(envelope[:12], envelope[12:], UUID(session_id).bytes).decode()
        try:
            delivered = send_session_invite_email(
                receiver_email=row["receiver_email"], sender_email=row["sender_email"],
                session_id=session_id, key_share=code, message=row["message"],
                expires_at=row["expires_at"].isoformat(), file_count=row["file_count"],
            )
        except Exception:
            delivered = False
        if delivered:
            cursor.execute(
                """UPDATE transfer_email_outbox SET delivered_at = NOW(), invitation_envelope = NULL
                   WHERE session_id = %s""", (session_id,)
            )
        else:
            cursor.execute(
                """UPDATE transfer_email_outbox SET attempt_count = attempt_count + 1,
                       next_attempt_at = NOW() + INTERVAL '2 minutes' WHERE session_id = %s""",
                (session_id,),
            )
        return delivered


def retry_invitations():
    with db_manager.get_cursor() as cursor:
        cursor.execute(
            """SELECT o.session_id FROM transfer_email_outbox o JOIN sessions s USING (session_id)
               WHERE o.invitation_envelope IS NOT NULL AND o.next_attempt_at <= NOW()
                 AND o.attempt_count < 5 AND s.expires_at > NOW() AND s.status = 'PENDING'
                 AND s.transfer_revoked_at IS NULL ORDER BY o.next_attempt_at LIMIT 20"""
        )
        ids = [row["session_id"] for row in cursor.fetchall()]
        cursor.execute(
            """UPDATE transfer_email_outbox o SET invitation_envelope = NULL FROM sessions s
               WHERE o.session_id = s.session_id AND o.invitation_envelope IS NOT NULL
                 AND (s.expires_at <= NOW() OR s.transfer_revoked_at IS NOT NULL OR o.attempt_count >= 5)"""
        )
    return sum(bool(deliver_invitation(session_id)) for session_id in ids)
