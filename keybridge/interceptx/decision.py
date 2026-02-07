"""
InterceptX Decision Engine

Combines weak signals from timing and consistency checks into a final verdict.
Uses deterministic, weighted scoring without machine learning or randomness.

Verdict levels:
- OK: No significant anomalies
- SUSPICIOUS: Weak evidence of tampering, warrants attention
- COMPROMISED: Strong evidence of MITM or tampering

Does NOT:
- Use machine learning or neural networks
- Require training data
- Make probabilistic predictions
"""

from typing import Dict, Optional

from . import binder, timing, consistency
from .models import Verdict


# Scoring weights (tunable, but deterministic)
WEIGHT_FINGERPRINT = 0.7  # Fingerprint mismatch is most critical
WEIGHT_TIMING = 0.3       # Timing anomalies are secondary


def evaluate_session(session_id: str) -> Verdict:
    """
    Evaluate session and return final verdict.
    
    Combines signals from:
    - Fingerprint consistency (primary signal - always available)
    - Timing variance (secondary signal - optional)
    
    Decision logic:
    - Fingerprint mismatch alone → COMPROMISED
    - High timing anomaly + moderate fingerprint → SUSPICIOUS
    - Low scores on both → OK
    
    Graceful Degradation:
    - Works with fingerprint alone if no RTT data provided
    - Timing score defaults to 0.0 when insufficient samples
    - Verdict can still detect MITM via fingerprint mismatch
    
    Args:
        session_id: Session identifier
    
    Returns:
        Verdict (OK, SUSPICIOUS, or COMPROMISED)
    
    Raises:
        RuntimeError: If session not registered
    """
    session = binder.get_session(session_id)
    if session is None:
        raise RuntimeError(f"Session {session_id} not registered")
    
    # Get individual anomaly scores
    fingerprint_score = consistency.compute_fingerprint_score(session_id)
    timing_score = timing.get_timing_score(session_id)
    
    # Compute weighted composite score
    composite_score = (
        WEIGHT_FINGERPRINT * fingerprint_score +
        WEIGHT_TIMING * timing_score
    )
    
    # Update session anomaly score
    session.anomaly_score = composite_score
    
    # Decision thresholds
    # Any fingerprint mismatch is critical
    if fingerprint_score > 0.0:
        verdict = Verdict.COMPROMISED
    elif composite_score >= 0.5:
        verdict = Verdict.SUSPICIOUS
    elif composite_score >= 0.2:
        verdict = Verdict.SUSPICIOUS
    else:
        verdict = Verdict.OK
    
    # Update and return verdict
    session.verdict = verdict
    return verdict


def get_anomaly_breakdown(session_id: str) -> Optional[Dict[str, float]]:
    """
    Get detailed breakdown of anomaly scores.
    
    Useful for debugging or detailed logging.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Dictionary with individual scores, or None if session not found
    """
    session = binder.get_session(session_id)
    if session is None:
        return None
    
    fingerprint_score = consistency.compute_fingerprint_score(session_id)
    timing_score = timing.get_timing_score(session_id)
    
    composite_score = (
        WEIGHT_FINGERPRINT * fingerprint_score +
        WEIGHT_TIMING * timing_score
    )
    
    return {
        "fingerprint_score": fingerprint_score,
        "timing_score": timing_score,
        "composite_score": composite_score,
        "weights": {
            "fingerprint": WEIGHT_FINGERPRINT,
            "timing": WEIGHT_TIMING,
        }
    }


def evaluate_batch(session_ids: list) -> Dict[str, Verdict]:
    """
    Evaluate multiple sessions in batch.
    
    Args:
        session_ids: List of session identifiers
    
    Returns:
        Dictionary mapping session_id to Verdict
    """
    results = {}
    for sid in session_ids:
        try:
            results[sid] = evaluate_session(sid)
        except RuntimeError:
            # Session not registered, skip
            continue
    return results


def get_verdict_summary(session_id: str) -> Optional[dict]:
    """
    Get human-readable summary of session verdict.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Dictionary with verdict and explanation, or None if not found
    """
    session = binder.get_session(session_id)
    if session is None:
        return None
    
    verdict = evaluate_session(session_id)
    breakdown = get_anomaly_breakdown(session_id)
    
    # Generate explanation
    explanations = []
    
    if breakdown["fingerprint_score"] > 0:
        explanations.append(
            f"Fingerprint mismatch detected "
            f"({session.fingerprint_mismatches} occurrences)"
        )
    
    if breakdown["timing_score"] > 0.5:
        explanations.append("High timing variance detected")
    elif breakdown["timing_score"] > 0.2:
        explanations.append("Moderate timing variance")
    
    if not explanations:
        explanations.append("No anomalies detected")
    
    return {
        "session_id": session_id,
        "verdict": verdict.value,
        "anomaly_score": session.anomaly_score,
        "breakdown": breakdown,
        "explanation": "; ".join(explanations),
        "fingerprint_mismatches": session.fingerprint_mismatches,
        "timing_samples": session.timing_window.get_sample_count(),
    }


def is_session_compromised(session_id: str) -> bool:
    """
    Quick check: is session compromised?
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if verdict is COMPROMISED, False otherwise
    """
    verdict = evaluate_session(session_id)
    return verdict == Verdict.COMPROMISED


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
