"""
Celery tasks for background processing
"""

import uuid
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any

from celery import current_task
from sqlalchemy.ext.asyncio import AsyncSession

from .celery_app import celery_app
from ..database import db_manager
from ..models import Session, User, KeyShare, AuditLog, SessionStatus, ShareStatus
from ..services.crypto_service import CryptoService
from ..services.email_service import EmailService
from ..services.session_service import SessionService
from ..services.agent_service import AgentService
from ..config import settings
import structlog


logger = structlog.get_logger(__name__)


def run_async(coro):
    """Helper to run async functions in Celery tasks"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_oob_email(self, session_id: str, recipient_email: str, half_oob: str):
    """
    Send OOB email with the second half of the key.
    
    Args:
        session_id: UUID of the session
        recipient_email: Email address to send to
        half_oob: The OOB half of the key
    """
    async def _send_email():
        async with db_manager.async_session_factory() as db:
            try:
                # Get session details
                session = await db.get(Session, uuid.UUID(session_id))
                if not session:
                    raise ValueError(f"Session {session_id} not found")
                
                # Update key share status
                key_share = None
                for share in session.key_shares:
                    if share.share_type.value == "oob":
                        key_share = share
                        break
                
                if key_share:
                    key_share.sent_at = datetime.now(timezone.utc)
                    key_share.status = ShareStatus.PENDING
                
                # Send email
                email_service = EmailService()
                await email_service.send_oob_email(
                    recipient_email=recipient_email,
                    session_id=session_id,
                    half_oob=half_oob,
                    document_name=session.document_name,
                    expires_at=session.expiry_ts
                )
                
                # Update status to sent
                if key_share:
                    key_share.status = ShareStatus.SENT
                
                await db.commit()
                
                logger.info("OOB email sent successfully", 
                          session_id=session_id, 
                          recipient=recipient_email)
                
            except Exception as e:
                await db.rollback()
                logger.error("Failed to send OOB email", 
                           session_id=session_id, 
                           error=str(e))
                
                # Update key share status to failed
                if key_share:
                    key_share.status = ShareStatus.FAILED
                    key_share.metadata = {"error": str(e), "retry_count": self.request.retries}
                    await db.commit()
                
                # Retry the task
                if self.request.retries < self.max_retries:
                    raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
                raise
    
    return run_async(_send_email())


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def rekey_session(self, session_id: str, reason: str = "agent_triggered"):
    """
    Perform session rekeying operation.
    
    Args:
        session_id: UUID of the session to rekey
        reason: Reason for rekeying
    """
    async def _rekey():
        async with db_manager.async_session_factory() as db:
            try:
                session_service = SessionService(db)
                await session_service.rekey_session(uuid.UUID(session_id), reason)
                
                logger.info("Session rekeyed successfully", 
                          session_id=session_id, 
                          reason=reason)
                
            except Exception as e:
                logger.error("Failed to rekey session", 
                           session_id=session_id, 
                           error=str(e))
                
                if self.request.retries < self.max_retries:
                    raise self.retry(exc=e, countdown=30 * (2 ** self.request.retries))
                raise
    
    return run_async(_rekey())


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def notify_user(self, user_id: str, message: str, notification_type: str = "security_alert"):
    """
    Send notification to user.
    
    Args:
        user_id: UUID of the user to notify
        message: Notification message
        notification_type: Type of notification
    """
    async def _notify():
        async with db_manager.async_session_factory() as db:
            try:
                # Get user details
                user = await db.get(User, uuid.UUID(user_id))
                if not user:
                    raise ValueError(f"User {user_id} not found")
                
                # Send notification email
                email_service = EmailService()
                await email_service.send_security_notification(
                    recipient_email=user.email,
                    user_name=user.name,
                    message=message,
                    notification_type=notification_type
                )
                
                # Create audit log
                audit = AuditLog(
                    user_id=user.id,
                    event_type=f"notification_{notification_type}",
                    metadata={"message": message, "method": "email"}
                )
                db.add(audit)
                await db.commit()
                
                logger.info("User notification sent", 
                          user_id=user_id, 
                          type=notification_type)
                
            except Exception as e:
                logger.error("Failed to send user notification", 
                           user_id=user_id, 
                           error=str(e))
                
                if self.request.retries < self.max_retries:
                    raise self.retry(exc=e, countdown=30 * (2 ** self.request.retries))
                raise
    
    return run_async(_notify())


@celery_app.task
def agent_event(event_type: str, payload: Dict[str, Any]):
    """
    Process agent events for risk assessment.
    
    Args:
        event_type: Type of event
        payload: Event data
    """
    async def _process_event():
        async with db_manager.async_session_factory() as db:
            try:
                agent_service = AgentService(db)
                await agent_service.process_event(event_type, payload)
                
                logger.info("Agent event processed", 
                          event_type=event_type, 
                          payload=payload)
                
            except Exception as e:
                logger.error("Failed to process agent event", 
                           event_type=event_type, 
                           error=str(e))
                raise
    
    return run_async(_process_event())