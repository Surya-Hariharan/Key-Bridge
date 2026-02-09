"""
InterceptX Timing Analysis

Analyzes round-trip time patterns for anomaly detection.
Detects timing drift that may indicate relay attacks or MITM proxies.
"""

from typing import Dict

from app.core.models import SessionState


def record_rtt(session_state: SessionState, rtt_ms: float) -> None:
    """
    Record RTT measurement for a session.
    
    Args:
        session_state: Session state object
        rtt_ms: Observed round-trip time in milliseconds
    
    Raises:
        ValueError: If RTT is negative
    """
    if rtt_ms < 0:
        raise ValueError("RTT cannot be negative")
    
    session_state.timing_window.add_sample(rtt_ms)


def get_timing_score(session_state: SessionState) -> float:
    """
    Compute timing anomaly score for a session.
    
    Uses variance-based detection to identify timing drift.
    Score is normalized to [0, 1].
    
    Args:
        session_state: Session state object
    
    Returns:
        Anomaly score between 0.0 (normal) and 1.0 (highly anomalous)
    """
    window = session_state.timing_window
    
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


def get_statistics(session_state: SessionState) -> Dict:
    """
    Get timing statistics for a session.
    
    Args:
        session_state: Session state object
    
    Returns:
        Dictionary with timing statistics
    """
    window = session_state.timing_window
    
    return {
        "sample_count": window.get_sample_count(),
        "mean_rtt": window.get_mean(),
        "variance": window.get_variance(),
        "std_dev": window.get_std_dev(),
    }
