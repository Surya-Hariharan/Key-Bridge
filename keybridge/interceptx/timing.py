"""
InterceptX Timing Analysis

Monitors round-trip times (RTT) for sessions and detects timing anomalies
that may indicate relay attacks or MITM proxies. Uses variance-based detection
rather than fixed thresholds, as baseline RTT varies by network conditions.

IMPORTANT - KeyBridge Reality:
    KeyBridge does NOT measure RTT at the application level.
    If you want timing-based detection, YOU MUST:
    1. Add RTT measurement to your message exchange code
    2. Call observe_rtt() after each round-trip
    3. Timing detection gracefully degrades if no RTT data provided

Does NOT:
- Measure RTT itself (application must provide this)
- Access network stack or packets
- Perform cryptographic timing attacks
- Fail or raise errors if RTT is never observed (returns score=0.0)
"""

from typing import Optional

from . import binder
from .models import SessionState


def update_rtt(session_id: str, rtt_ms: float) -> None:
    """
    Update RTT measurement for a session.
    
    Adds a new RTT sample to the session's timing window.
    This should be called after each round-trip message exchange.
    
    Args:
        session_id: Session identifier
        rtt_ms: Observed round-trip time in milliseconds
    
    Raises:
        ValueError: If RTT is negative
        RuntimeError: If session not registered
    """
    if rtt_ms < 0:
        raise ValueError("RTT cannot be negative")
    
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    session.timing_window.add_sample(rtt_ms)


def get_timing_score(session_id: str) -> float:
    """
    Compute timing anomaly score for a session.
    
    Uses variance-based detection to identify timing drift that may
    indicate a MITM proxy or relay attack. Score is normalized to [0, 1].
    
    Detection logic:
    - Requires at least 10 samples for baseline
    - Computes coefficient of variation (CV = std_dev / mean)
    - High CV indicates unstable/suspicious timing
    - Returns 0.0 if insufficient data
    
    Graceful Degradation:
    - If NO RTT samples exist, returns 0.0 (no evidence)
    - This allows fingerprint-only detection when RTT unavailable
    - Detection works best with both fingerprint + timing signals
    
    Args:
        session_id: Session identifier
    
    Returns:
        Timing anomaly score (0.0 = normal, 1.0 = highly suspicious)
    
    Raises:
        RuntimeError: If session not registered
    """
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    window = session.timing_window
    
    # Need minimum samples for meaningful statistics
    if window.get_sample_count() < 10:
        return 0.0
    
    mean = window.get_mean()
    std_dev = window.get_std_dev()
    
    if mean is None or std_dev is None or mean == 0:
        return 0.0
    
    # Coefficient of Variation: normalized measure of dispersion
    cv = std_dev / mean
    
    # Scoring heuristic:
    # CV < 0.2: Normal network jitter (score = 0)
    # CV 0.2-0.5: Moderate variance (score increases linearly)
    # CV > 0.5: High variance, likely relay/proxy (score = 1.0)
    
    if cv < 0.2:
        return 0.0
    elif cv > 0.5:
        return 1.0
    else:
        # Linear interpolation between 0.2 and 0.5
        return (cv - 0.2) / (0.5 - 0.2)


def get_baseline_timing(session_id: str) -> Optional[dict]:
    """
    Get baseline timing statistics for a session.
    
    Provides mean, variance, and std_dev for diagnostics.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Dictionary with timing stats, or None if session not found
    """
    session = binder.get_session(session_id)
    if session is None:
        return None
    
    window = session.timing_window
    
    return {
        "sample_count": window.get_sample_count(),
        "mean_rtt": window.get_mean(),
        "variance": window.get_variance(),
        "std_dev": window.get_std_dev(),
    }


def detect_sudden_shift(session_id: str, threshold: float = 2.0) -> bool:
    """
    Detect sudden shift in RTT distribution.
    
    Compares the most recent sample against the baseline mean.
    A shift of more than 'threshold' standard deviations may indicate
    a routing change or proxy injection.
    
    Args:
        session_id: Session identifier
        threshold: Number of standard deviations for alarm (default 2.0)
    
    Returns:
        True if sudden shift detected, False otherwise
    
    Raises:
        RuntimeError: If session not registered
    """
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    window = session.timing_window
    
    # Need sufficient baseline
    if window.get_sample_count() < 10:
        return False
    
    mean = window.get_mean()
    std_dev = window.get_std_dev()
    
    if mean is None or std_dev is None or std_dev == 0:
        return False
    
    # Get most recent sample
    if not window.samples:
        return False
    
    latest = window.samples[-1]
    
    # Compute z-score
    z_score = abs(latest - mean) / std_dev
    
    return z_score > threshold


def is_timing_stable(session_id: str) -> bool:
    """
    Check if session timing is stable.
    
    Stable timing suggests a direct connection without proxies.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if timing is stable, False otherwise
    """
    score = get_timing_score(session_id)
    return score < 0.3  # Low anomaly score = stable
