"""
Audit logging system for KeyBridge

Provides structured JSON logging for all security-critical events.
Ensures no secrets (private keys, S_A, S_B, K_full) are logged.
"""

import uuid
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from ..storage.models import AuditLog


def append_audit(
    db: Session,
    event_type: str,
    actor: str,
    session_id: Optional[uuid.UUID] = None,
    metadata: Optional[Dict[str, Any]] = None,
    trace_id: Optional[str] = None
) -> AuditLog:
    """
    Append an audit log entry.
    
    Args:
        db: Database session
        event_type: Type of event (e.g., 'session_created', 'token_verified')
        actor: Who performed the action ('server', 'initiator', 'responder', 'worker')
        session_id: Optional UUID of associated DH session
        metadata: Optional dict of additional context (no secrets!)
        trace_id: Optional trace ID for distributed tracing
    
    Returns:
        Created AuditLog instance
    
    Security: NEVER include sensitive data in metadata:
    - No private keys, shared secrets, S_A, S_B, K_full
    - No raw token payloads (only token_id or references)
    - No plaintext passwords or envelope keys
    
    Examples:
        append_audit(db, 'session_created', 'initiator', 
                    session_id=sess_id, metadata={'recipient': 'bob@example.com'})
        append_audit(db, 'vrh_verified', 'server',
                    session_id=sess_id, metadata={'vrh_tag': vrh[:16]+'...'})
    """
    # Sanitize metadata: ensure no secret keys present
    if metadata:
        metadata = _sanitize_metadata(metadata)
    
    # Add trace_id to metadata if provided
    if trace_id and metadata:
        metadata['trace_id'] = trace_id
    elif trace_id:
        metadata = {'trace_id': trace_id}
    
    audit_entry = AuditLog(
        session_id=session_id,
        event_type=event_type,
        actor=actor,
        event_metadata=metadata,
        timestamp=datetime.now(timezone.utc)
    )
    
    db.add(audit_entry)
    db.commit()
    db.refresh(audit_entry)
    
    return audit_entry


def _sanitize_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove sensitive keys from metadata.
    
    Blocked keys:
    - private_key, priv_key, secret, s_a, s_b, k_full
    - password, token_blob (unless it's a reference)
    - envelope_key (only refs allowed)
    """
    blocked_keys = {
        'private_key', 'priv_key', 'priv', 'secret',
        's_a', 's_b', 'k_full', 'shared_secret',
        'password', 'password_hash',
        'envelope_key', 'master_key'
    }
    
    sanitized = {}
    for key, value in metadata.items():
        if key.lower() in blocked_keys:
            sanitized[key] = '[REDACTED]'
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_metadata(value)
        else:
            sanitized[key] = value
    
    return sanitized


def get_session_audit(db: Session, session_id: uuid.UUID) -> list:
    """
    Retrieve all audit entries for a session.
    
    Args:
        db: Database session
        session_id: UUID of DH session
    
    Returns:
        List of audit entries as dicts (ordered by timestamp)
    """
    entries = db.query(AuditLog).filter(
        AuditLog.session_id == session_id
    ).order_by(AuditLog.timestamp.asc()).all()
    
    return [
        {
            'id': entry.id,
            'event_type': entry.event_type,
            'actor': entry.actor,
            'timestamp': entry.timestamp.isoformat(),
            'metadata': entry.event_metadata or {}
        }
        for entry in entries
    ]


# Standard event types (for reference)
EVENT_TYPES = {
    'session_created': 'DH session initiated',
    'dh_complete': 'DH exchange completed, shared secret derived',
    'vrh_verified': 'VRH integrity tag verified',
    'vrh_failed': 'VRH integrity tag mismatch (potential MITM)',
    'token_created': 'OOB token created and signed',
    'token_enqueued': 'Token enqueued for email delivery',
    'token_sent': 'Email sent to recipient',
    'token_delivered': 'Email delivery confirmed',
    'token_verified': 'Recipient verified OOB token',
    'token_expired': 'Token expired before use',
    'token_used_twice': 'Attempted double-use of token',
    'reconstruction_requested': 'Recipient requested key reconstruction',
    'file_encrypted': 'File encrypted with K_full',
    'file_decrypted': 'File decrypted successfully',
    'session_expired': 'Session expired',
    'error': 'Error occurred',
}
