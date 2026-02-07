"""
InterceptX Public API

This is the ONLY module that KeyBridge code should import and use.
All InterceptX functionality is exposed through clean, stable functions.

Internal implementation details in keybridge.interceptx.* are private
and may change. Always use this interface for forward compatibility.

Typical integration pattern:

    from keybridge.interfaces import interceptx_api
    
    # When establishing a new session
    interceptx_api.attach_session(
        session_id=session.id,
        fingerprint=session.peer_fingerprint,
        params={"window_size": 100}
    )
    
    # After each message round-trip
    interceptx_api.observe_rtt(session.id, measured_rtt_ms)
    
    # Periodically or before critical operations
    verdict = interceptx_api.evaluate(session.id)
    if verdict == "compromised":
        # Terminate session, alert user, or take other action
        handle_compromised_session(session.id)
"""

from typing import Optional, Dict

from ..interceptx import binder, timing, consistency, decision
from ..interceptx.models import Verdict


def attach_session(
    session_id: str,
    fingerprint: str,
    params: Optional[dict] = None
) -> bool:
    """
    Attach InterceptX monitoring to a KeyBridge session.
    
    Call this once when a session is established, before any messages
    are exchanged. Provide the session ID and the peer's fingerprint
    (typically a hash of their public key).
    
    Args:
        session_id: Unique session identifier from KeyBridge
        fingerprint: Hash or fingerprint of peer's identity/key
        params: Optional configuration (e.g., {"window_size": 100})
    
    Returns:
        True on success, False if session already attached
    
    Raises:
        ValueError: Invalid input (empty session_id or fingerprint)
    
    Example:
        attach_session("session-123", "a1b2c3d4e5f6...", {"window_size": 50})
    """
    try:
        binder.register_session(session_id, fingerprint, params)
        return True
    except RuntimeError:
        # Session already registered
        return False


def observe_rtt(session_id: str, rtt_ms: float) -> None:
    """
    Report a round-trip time measurement to InterceptX.
    
    Call this after each request-response exchange. RTT should be
    measured in milliseconds at the application layer (not network layer).
    
    IMPORTANT - KeyBridge Reality:
        KeyBridge does NOT measure RTT. You must add timing measurement
        to your code if you want timing-based MITM detection.
        
        Without RTT data:
        - Timing detection is disabled (score = 0.0)
        - Fingerprint detection still works normally
        - Verdict can still detect MITM via fingerprint mismatch
    
    Args:
        session_id: Session identifier
        rtt_ms: Measured round-trip time in milliseconds
    
    Raises:
        ValueError: Negative RTT
        RuntimeError: Session not attached
    
    Example (if you add RTT measurement to KeyBridge):
        start = time.time()
        response = send_message(request)
        rtt = (time.time() - start) * 1000
        observe_rtt("session-123", rtt)
    """
    timing.update_rtt(session_id, rtt_ms)


def verify_fingerprint(session_id: str, observed_fingerprint: str) -> bool:
    """
    Verify that an observed fingerprint matches the session baseline.
    
    Call this whenever you re-derive or re-observe the peer's fingerprint
    (e.g., during rekeying or handshake verification). A mismatch indicates
    possible MITM attack.
    
    Args:
        session_id: Session identifier
        observed_fingerprint: Currently observed fingerprint
    
    Returns:
        True if fingerprint matches, False if mismatch
    
    Raises:
        ValueError: Empty fingerprint
        RuntimeError: Session not attached
    
    Example:
        fp = compute_peer_fingerprint()
        if not verify_fingerprint("session-123", fp):
            alert_user("Fingerprint mismatch!")
    """
    return consistency.check_fingerprint(session_id, observed_fingerprint)


def evaluate(session_id: str) -> str:
    """
    Evaluate session and return verdict.
    
    Combines all available signals (timing, fingerprint consistency)
    and returns a final assessment. Call this periodically or before
    sensitive operations.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Verdict as string: "ok", "suspicious", or "compromised"
    
    Raises:
        RuntimeError: Session not attached
    
    Example:
        verdict = evaluate("session-123")
        if verdict == "compromised":
            terminate_session()
    """
    verdict = decision.evaluate_session(session_id)
    return verdict.value


def get_session_status(session_id: str) -> Optional[dict]:
    """
    Get detailed status for a session.
    
    Provides diagnostic information including scores, timing stats,
    and verdict explanation.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Dictionary with session status, or None if not found
    
    Example:
        status = get_session_status("session-123")
        print(status["verdict"])
        print(status["explanation"])
    """
    return decision.get_verdict_summary(session_id)


def detach_session(session_id: str) -> bool:
    """
    Remove InterceptX monitoring from a session.
    
    Call this when a session ends normally. Frees resources.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if session was detached, False if not found
    
    Example:
        detach_session("session-123")
    """
    return binder.remove_session(session_id)


def is_session_attached(session_id: str) -> bool:
    """
    Check if a session is currently being monitored.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if session is attached, False otherwise
    
    Example:
        if not is_session_attached("session-123"):
            attach_session("session-123", fingerprint)
    """
    return binder.session_exists(session_id)


def get_active_sessions() -> list:
    """
    List all sessions currently being monitored.
    
    Returns:
        List of session IDs
    
    Example:
        sessions = get_active_sessions()
        for sid in sessions:
            print(evaluate(sid))
    """
    return binder.get_registry().get_all_session_ids()


def get_session_count() -> int:
    """
    Get count of active monitored sessions.
    
    Returns:
        Number of sessions
    
    Example:
        print(f"Monitoring {get_session_count()} sessions")
    """
    return binder.get_registry().get_session_count()


def get_timing_statistics(session_id: str) -> Optional[dict]:
    """
    Get timing statistics for a session.
    
    Useful for debugging or detailed analysis.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Dictionary with timing stats, or None if not found
    
    Example:
        stats = get_timing_statistics("session-123")
        print(f"Mean RTT: {stats['mean_rtt']} ms")
    """
    return timing.get_baseline_timing(session_id)


# Convenience re-exports for type checking
Verdict = Verdict


__all__ = [
    "attach_session",
    "observe_rtt",
    "verify_fingerprint",
    "evaluate",
    "get_session_status",
    "detach_session",
    "is_session_attached",
    "get_active_sessions",
    "get_session_count",
    "get_timing_statistics",
    "Verdict",
]
