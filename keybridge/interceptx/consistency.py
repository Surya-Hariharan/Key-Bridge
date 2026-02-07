"""
InterceptX Consistency Checker

Verifies fingerprint invariance across a session. In a secure session,
the peer's fingerprint (e.g., hash of public key) should remain constant.
A change indicates possible key substitution or MITM attack.

Does NOT:
- Compute cryptographic fingerprints (KeyBridge provides these)
- Perform key validation or certificate checking
- Access cryptographic primitives
"""

from typing import Optional

from . import binder
from .models import SessionState


def check_fingerprint(session_id: str, observed_fingerprint: str) -> bool:
    """
    Verify that observed fingerprint matches the registered baseline.
    
    In a normal session, the fingerprint should never change.
    A mismatch is strong evidence of tampering.
    
    Args:
        session_id: Session identifier
        observed_fingerprint: Fingerprint observed in current message
    
    Returns:
        True if fingerprint matches baseline, False if mismatch
    
    Raises:
        ValueError: If observed_fingerprint is empty
        RuntimeError: If session not registered
    """
    if not observed_fingerprint:
        raise ValueError("observed_fingerprint cannot be empty")
    
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    # Compare against baseline
    is_match = (session.fingerprint == observed_fingerprint)
    
    # Track mismatches for decision logic
    if not is_match:
        session.fingerprint_mismatches += 1
    
    return is_match


def get_fingerprint_mismatch_count(session_id: str) -> int:
    """
    Get total number of fingerprint mismatches for a session.
    
    Even a single mismatch is highly suspicious in most protocols.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Count of observed fingerprint mismatches
    
    Raises:
        RuntimeError: If session not registered
    """
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    return session.fingerprint_mismatches


def get_baseline_fingerprint(session_id: str) -> Optional[str]:
    """
    Retrieve the baseline fingerprint for a session.
    
    This is the fingerprint that was registered when the session started.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Baseline fingerprint, or None if session not found
    """
    session = binder.get_session(session_id)
    if session is None:
        return None
    
    return session.fingerprint


def is_fingerprint_stable(session_id: str) -> bool:
    """
    Check if fingerprint has remained stable throughout the session.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if no mismatches, False otherwise
    
    Raises:
        RuntimeError: If session not registered
    """
    return get_fingerprint_mismatch_count(session_id) == 0


def compute_fingerprint_score(session_id: str) -> float:
    """
    Compute fingerprint anomaly score.
    
    Any fingerprint mismatch is treated as highly suspicious.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Anomaly score: 0.0 if no mismatches, 1.0 if any mismatch detected
    
    Raises:
        RuntimeError: If session not registered
    """
    mismatches = get_fingerprint_mismatch_count(session_id)
    
    # Any mismatch is critical
    if mismatches > 0:
        return 1.0
    
    return 0.0


def validate_fingerprint_format(fingerprint: str) -> bool:
    """
    Perform basic validation on fingerprint format.
    
    This does NOT validate cryptographic correctness, only basic structure.
    Helps catch programming errors in KeyBridge integration.
    
    KeyBridge Reality:
        - Fingerprints are 6-character uppercase alphanumeric strings
        - Format: HMAC-SHA256(...) truncated to base36
        - Example: "ABC123", "XYZ789"
    
    Args:
        fingerprint: Fingerprint string to validate
    
    Returns:
        True if format appears valid, False otherwise
    """
    if not fingerprint:
        return False
    
    # KeyBridge fingerprints are exactly 6 characters (uppercase alphanumeric)
    # Allow some flexibility for other implementations (4-64 chars)
    if len(fingerprint) < 4 or len(fingerprint) > 64:
        return False
    
    # Should not contain whitespace
    if any(c.isspace() for c in fingerprint):
        return False
    
    return True


def reset_mismatch_count(session_id: str) -> None:
    """
    Reset fingerprint mismatch counter (for testing or recovery).
    
    WARNING: Use with extreme caution. Resetting the counter may
    hide evidence of an attack.
    
    Args:
        session_id: Session identifier
    
    Raises:
        RuntimeError: If session not registered
    """
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    session.fingerprint_mismatches = 0
