"""
InterceptX Verdict Engine

Combines timing and fingerprint signals into final verdict.
Uses deterministic, weighted scoring without machine learning.
"""

from app.core.models import SessionState, Verdict
from app.core import timing_analyzer, fingerprint_verifier


# Scoring weights (tunable, deterministic)
WEIGHT_FINGERPRINT = 0.7  # Fingerprint mismatch is most critical
WEIGHT_TIMING = 0.3       # Timing anomalies are secondary

# Verdict thresholds
SUSPICIOUS_THRESHOLD = 0.4
COMPROMISED_THRESHOLD = 0.7


def compute_verdict(session_state: SessionState) -> Verdict:
    """
    Compute final verdict for a session.
    
    Combines fingerprint and timing scores with weighted formula.
    
    Args:
        session_state: Session state object
    
    Returns:
        Verdict enum (OK, SUSPICIOUS, or COMPROMISED)
    """
    # Get individual anomaly scores
    fingerprint_score = fingerprint_verifier.get_fingerprint_score(session_state)
    timing_score = timing_analyzer.get_timing_score(session_state)
    
    # Compute weighted composite score
    composite_score = (
        WEIGHT_FINGERPRINT * fingerprint_score +
        WEIGHT_TIMING * timing_score
    )
    
    # Update session anomaly score
    session_state.anomaly_score = composite_score
    
    # Determine verdict
    # Any fingerprint mismatch is critical
    if fingerprint_score > 0.0:
        verdict = Verdict.COMPROMISED
    elif composite_score >= COMPROMISED_THRESHOLD:
        verdict = Verdict.COMPROMISED
    elif composite_score >= SUSPICIOUS_THRESHOLD:
        verdict = Verdict.SUSPICIOUS
    else:
        verdict = Verdict.OK
    
    # Update and return verdict
    session_state.verdict = verdict
    return verdict


def compute_anomaly_score(session_state: SessionState) -> float:
    """
    Compute composite anomaly score without changing verdict.
    
    Args:
        session_state: Session state object
    
    Returns:
        Anomaly score between 0.0 and 1.0
    """
    fingerprint_score = fingerprint_verifier.get_fingerprint_score(session_state)
    timing_score = timing_analyzer.get_timing_score(session_state)
    
    return (
        WEIGHT_FINGERPRINT * fingerprint_score +
        WEIGHT_TIMING * timing_score
    )


def explain_verdict(session_state: SessionState) -> str:
    """
    Generate human-readable explanation of verdict.
    
    Args:
        session_state: Session state object
    
    Returns:
        Explanation string
    """
    fingerprint_score = fingerprint_verifier.get_fingerprint_score(session_state)
    timing_score = timing_analyzer.get_timing_score(session_state)
    
    if fingerprint_score > 0.0:
        return f"Fingerprint mismatch detected ({session_state.fingerprint_mismatches} occurrences)"
    elif timing_score > 0.5:
        return "High timing variance detected"
    elif timing_score > 0.2:
        return "Moderate timing anomaly detected"
    else:
        return "No anomalies detected"


def is_session_suspicious(session_id: str) -> bool:
    """
    Quick check: is session suspicious or worse?
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if verdict is SUSPICIOUS or COMPROMISED
    """
    verdict = evaluate_session(session_id)
    return verdict in (Verdict.SUSPICIOUS, Verdict.COMPROMISED)


def is_session_ok(session_id: str) -> bool:
    """
    Quick check: is session okay?
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if verdict is OK
    """
    verdict = evaluate_session(session_id)
    return verdict == Verdict.OK


def set_weights(fingerprint_weight: float, timing_weight: float) -> None:
    """
    Adjust detection weights (for tuning or testing).
    
    Weights should sum to 1.0 for normalized scoring.
    
    Args:
        fingerprint_weight: Weight for fingerprint score (0.0-1.0)
        timing_weight: Weight for timing score (0.0-1.0)
    
    Raises:
        ValueError: If weights are invalid
    """
    global WEIGHT_FINGERPRINT, WEIGHT_TIMING
    
    if not (0.0 <= fingerprint_weight <= 1.0):
        raise ValueError("fingerprint_weight must be in [0, 1]")
    if not (0.0 <= timing_weight <= 1.0):
        raise ValueError("timing_weight must be in [0, 1]")
    
    total = fingerprint_weight + timing_weight
    if abs(total - 1.0) > 0.01:
        raise ValueError(f"Weights should sum to 1.0, got {total}")
    
    WEIGHT_FINGERPRINT = fingerprint_weight
    WEIGHT_TIMING = timing_weight


def get_weights() -> dict:
    """
    Get current detection weights.
    
    Returns:
        Dictionary with current weights
    """
    return {
        "fingerprint": WEIGHT_FINGERPRINT,
        "timing": WEIGHT_TIMING,
    }
