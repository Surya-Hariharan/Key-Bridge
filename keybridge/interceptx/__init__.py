"""
InterceptX - Passive Session Monitoring for KeyBridge

A lightweight, read-only layer that detects potential Man-in-the-Middle (MITM)
behavior by monitoring session fingerprints and timing patterns.

InterceptX operates strictly at the session level and does NOT:
- Inspect packet payloads
- Perform cryptographic operations
- Open network sockets
- Modify KeyBridge internals
- Assume TLS implementation details

Public API:
    Use the `keybridge.interfaces.interceptx_api` module for all interactions.

Internal modules (do not import directly from KeyBridge):
    - models: Data structures (SessionState, TimingWindow, Verdict)
    - binder: Session registration
    - timing: RTT analysis
    - consistency: Fingerprint verification
    - decision: Verdict computation

Example usage (via interface):
    from keybridge.interfaces import interceptx_api
    
    # Register a session
    interceptx_api.attach_session(
        session_id="abc-123",
        fingerprint="a1b2c3d4..."
    )
    
    # Report RTT observations
    interceptx_api.observe_rtt("abc-123", 45.2)
    
    # Evaluate session
    verdict = interceptx_api.evaluate("abc-123")
    print(verdict)  # OK, SUSPICIOUS, or COMPROMISED

Version: 1.0.0
Author: KeyBridge Security Team
License: See LICENSE file
"""

__version__ = "1.0.0"
__author__ = "KeyBridge Security Team"

# Export key types for convenience (optional)
from .models import Verdict, SessionState, TimingWindow

__all__ = [
    "Verdict",
    "SessionState",
    "TimingWindow",
]
