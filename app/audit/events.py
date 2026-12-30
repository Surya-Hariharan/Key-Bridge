"""
Audit logging utilities
Comprehensive audit trail for security-critical actions
"""

import uuid
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any
import structlog

from app.infrastructure.postgres import db_manager

logger = structlog.get_logger(__name__)


class AuditLogger:
    """Audit logging for security events"""
    
    @staticmethod
    def record(cursor, action, resource_type, *, user_id=None, resource_id=None,
               session_id=None, status="SUCCESS", ip_address=None, user_agent=None, metadata=None):
        cursor.execute(
            """INSERT INTO audit_logs
               (user_id, session_id, action, resource_type, resource_id, status,
                ip_address, user_agent, metadata)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (user_id, session_id, action, resource_type, resource_id, status, ip_address,
             user_agent, json.dumps(metadata or {})),
        )
        return cursor.fetchone()["id"]

    @staticmethod
    def log_event(
        action: str,
        resource_type: str,
        status: str = 'SUCCESS',
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Log an audit event.
        
        Args:
            action: Action performed (e.g., 'SESSION_CREATED')
            resource_type: Type of resource (e.g., 'session', 'user')
            status: Event status ('SUCCESS', 'FAILURE', 'UNAUTHORIZED')
            user_id: User who performed the action
            session_id: Related session ID
            resource_id: ID of the affected resource
            ip_address: Client IP address
            user_agent: Client user agent
            metadata: Additional context
            
        Returns:
            Audit log ID or None if failed
        """
        try:
            with db_manager.get_cursor() as cursor:
                audit_id = str(uuid.uuid4())
                
                cursor.execute(
                    """
                    INSERT INTO audit_logs (
                        id, user_id, session_id, action, resource_type,
                        resource_id, status, ip_address, user_agent, metadata, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        audit_id,
                        user_id,
                        session_id,
                        action,
                        resource_type,
                        resource_id,
                        status,
                        ip_address,
                        user_agent,
                        json.dumps(metadata or {}),
                        datetime.now(timezone.utc)
                    )
                )
                
                result = cursor.fetchone()
                
                if result:
                    logger.info(
                        "Audit event logged",
                        audit_id=result['id'],
                        action=action,
                        user_id=user_id,
                        status=status
                    )
                    return result['id']
                
                return None
                
        except Exception as e:
            logger.error("Failed to log audit event", error=str(e), action=action)
            return None
    
    @staticmethod
    def log_session_created(
        user_id: str,
        session_id: str,
        receiver_email: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log session creation event"""
        return AuditLogger.log_event(
            action='SESSION_CREATED',
            resource_type='session',
            user_id=user_id,
            session_id=session_id,
            resource_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={'receiver_email': receiver_email}
        )
    
    @staticmethod
    def log_session_accessed(
        user_id: str,
        session_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log session access event"""
        return AuditLogger.log_event(
            action='SESSION_ACCESSED',
            resource_type='session',
            user_id=user_id,
            session_id=session_id,
            resource_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @staticmethod
    def log_session_suspended(
        user_id: str,
        session_id: str,
        reason: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log session suspension event"""
        return AuditLogger.log_event(
            action='SESSION_SUSPENDED',
            resource_type='session',
            user_id=user_id,
            session_id=session_id,
            resource_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={'reason': reason}
        )
    
    @staticmethod
    def log_unauthorized_access(
        user_id: str,
        session_id: str,
        reason: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log unauthorized access attempt"""
        return AuditLogger.log_event(
            action='UNAUTHORIZED_ACCESS',
            resource_type='session',
            status='UNAUTHORIZED',
            user_id=user_id,
            session_id=session_id,
            resource_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={'reason': reason}
        )
    
    @staticmethod
    def log_user_suspended(
        admin_id: str,
        target_user_id: str,
        reason: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log user suspension by admin"""
        return AuditLogger.log_event(
            action='USER_SUSPENDED',
            resource_type='user',
            user_id=admin_id,
            resource_id=target_user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={'reason': reason, 'target_user_id': target_user_id}
        )
    
    @staticmethod
    def log_user_activated(
        admin_id: str,
        target_user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log user activation by admin"""
        return AuditLogger.log_event(
            action='USER_ACTIVATED',
            resource_type='user',
            user_id=admin_id,
            resource_id=target_user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={'target_user_id': target_user_id}
        )
    
    @staticmethod
    def log_user_role_changed(
        admin_id: str,
        target_user_id: str,
        old_role: str,
        new_role: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log user role change by admin"""
        return AuditLogger.log_event(
            action='USER_ROLE_CHANGED',
            resource_type='user',
            user_id=admin_id,
            resource_id=target_user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                'target_user_id': target_user_id,
                'old_role': old_role,
                'new_role': new_role
            }
        )
    
    @staticmethod
    def log_user_profile_updated(
        user_id: str,
        updated_fields: list,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log user profile update"""
        return AuditLogger.log_event(
            action='USER_PROFILE_UPDATED',
            resource_type='user',
            user_id=user_id,
            resource_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={'updated_fields': updated_fields}
        )
    
    @staticmethod
    def get_session_audit_trail(session_id: str) -> list:
        """
        Get complete audit trail for a session.
        
        Args:
            session_id: Session ID
            
        Returns:
            List of audit log entries
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 
                        al.id, al.user_id, al.action, al.resource_type,
                        al.resource_id, al.status, al.ip_address,
                        al.metadata, al.created_at,
                        u.email as user_email
                    FROM audit_logs al
                    LEFT JOIN users u ON al.user_id = u.id
                    WHERE al.session_id = %s
                    ORDER BY al.created_at DESC
                    """,
                    (session_id,)
                )
                
                logs = cursor.fetchall()
                
                return [
                    {
                        'id': log['id'],
                        'user_id': log['user_id'],
                        'user_email': log['user_email'],
                        'action': log['action'],
                        'resource_type': log['resource_type'],
                        'resource_id': log['resource_id'],
                        'status': log['status'],
                        'ip_address': str(log['ip_address']) if log['ip_address'] else None,
                        'metadata': log['metadata'],
                        'created_at': log['created_at'].isoformat()
                    }
                    for log in logs
                ]
                
        except Exception as e:
            logger.error("Failed to get audit trail", error=str(e), session_id=session_id)
            return []
