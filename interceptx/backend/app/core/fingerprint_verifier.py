"""
InterceptX Fingerprint Verifier

Verifies peer fingerprint consistency across session lifetime.
Detects fingerprint changes that indicate MITM attacks.
"""

from app.core.models import SessionState


def verify_fingerprint(session_state: SessionState, observed_fingerprint: str) -> bool:
    """
    Verify that observed fingerprint matches the registered baseline.
    
    In a normal session, the fingerprint should never change.
    A mismatch is strong evidence of tampering.
    
    Args:
        session_state: Session state object
        observed_fingerprint: Currently observed peer fingerprint
    
    Returns:
        True if match, False if mismatch (increments mismatch count)
    """
    if observed_fingerprint == session_state.fingerprint:
        return True
    else:
        # Mismatch detected - increment counter
        session_state.fingerprint_mismatches += 1
        return False


def get_fingerprint_score(session_state: SessionState) -> float:
    """
    Compute fingerprint anomaly score.
    
    Any mismatch results in maximum score (1.0) as this is
    a critical security indicator.
    
    Args:
        session_state: Session state object
    
    Returns:
        1.0 if any mismatches detected, 0.0 otherwise
    """
    if session_state.fingerprint_mismatches > 0:
        return 1.0
    return 0.0
