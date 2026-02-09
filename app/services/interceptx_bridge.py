"""
InterceptX Bridge Service

Provides seamless integration between Keybridge sessions and InterceptX
passive session monitoring. All calls are non-blocking and fail-safe —
InterceptX being unavailable never impacts Keybridge operations.

Integration points:
    - Session creation → auto-register with InterceptX
    - Session join/activate → feed fingerprint baseline
    - RTT measurements → feed timing data for anomaly detection
    - Fingerprint verification → forward results to InterceptX
    - Session completion/deletion → detach from InterceptX
    - Verdict polling → check session integrity

Architecture:
    Keybridge (Flask + psycopg2) ──HTTP──► InterceptX (FastAPI + SQLAlchemy)
    Port 5000                              Port 8001
"""

import os
import time
import hashlib
import threading
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import structlog

try:
    import requests
except ImportError:
    requests = None

logger = structlog.get_logger(__name__)

# ============================================================================
# Configuration
# ============================================================================

# InterceptX backend URL (configurable via env)
INTERCEPTX_BASE_URL = os.getenv("INTERCEPTX_URL", "http://localhost:8001")
INTERCEPTX_API_PREFIX = "/api/v1"
INTERCEPTX_TIMEOUT = int(os.getenv("INTERCEPTX_TIMEOUT", "5"))  # seconds
INTERCEPTX_ENABLED = os.getenv("INTERCEPTX_ENABLED", "true").lower() in ("true", "1", "yes")
INTERCEPTX_RTT_AUTO_FEED = os.getenv("INTERCEPTX_RTT_AUTO_FEED", "true").lower() in ("true", "1", "yes")

# RTT measurement interval (seconds) for background monitoring
RTT_POLL_INTERVAL = int(os.getenv("INTERCEPTX_RTT_INTERVAL", "10"))


def _api_url(path: str) -> str:
    """Construct full InterceptX API URL."""
    return f"{INTERCEPTX_BASE_URL}{INTERCEPTX_API_PREFIX}{path}"


def _is_available() -> bool:
    """Check if InterceptX is enabled and requests library is available."""
    if not INTERCEPTX_ENABLED:
        return False
    if requests is None:
        logger.warning("InterceptX bridge disabled: 'requests' library not installed")
        return False
    return True


# ============================================================================
# Session Registration
# ============================================================================

def register_session(
    session_id: str,
    peer_fingerprint: str,
    params: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Register a Keybridge session with InterceptX for monitoring.
    
    Called automatically when a session is created in Keybridge.
    Uses the session_id and a fingerprint derived from the session's
    cryptographic material (public key hash).
    
    Args:
        session_id: Keybridge session UUID
        peer_fingerprint: Hash of peer's public key or session fingerprint
        params: Optional InterceptX parameters (e.g., window_size)
    
    Returns:
        True if registered successfully, False if failed (non-fatal)
    """
    if not _is_available():
        return False
    
    try:
        payload = {
            "session_id": session_id,
            "peer_fingerprint": peer_fingerprint,
            "params": params or {}
        }
        
        response = requests.post(
            _api_url("/sessions"),
            json=payload,
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 201:
            logger.info(
                "InterceptX: Session registered for monitoring",
                session_id=session_id,
                fingerprint=peer_fingerprint[:16] + "..."
            )
            return True
        elif response.status_code == 400:
            # Session may already be registered — not an error
            logger.debug(
                "InterceptX: Session already registered or invalid",
                session_id=session_id,
                response=response.json()
            )
            return True
        else:
            logger.warning(
                "InterceptX: Unexpected response during registration",
                session_id=session_id,
                status_code=response.status_code,
                response=response.text[:200]
            )
            return False
            
    except requests.exceptions.ConnectionError:
        logger.debug(
            "InterceptX: Service unavailable (session registration skipped)",
            session_id=session_id
        )
        return False
    except requests.exceptions.Timeout:
        logger.warning(
            "InterceptX: Timeout during session registration",
            session_id=session_id
        )
        return False
    except Exception as e:
        logger.error(
            "InterceptX: Unexpected error during session registration",
            session_id=session_id,
            error=str(e)
        )
        return False


# ============================================================================
# RTT Measurement Feed
# ============================================================================

def record_rtt(session_id: str, rtt_ms: float) -> bool:
    """
    Feed an RTT measurement to InterceptX for anomaly analysis.
    
    Args:
        session_id: Session UUID
        rtt_ms: Round-trip time in milliseconds
    
    Returns:
        True if recorded, False if failed
    """
    if not _is_available():
        return False
    
    try:
        response = requests.post(
            _api_url(f"/sessions/{session_id}/rtt"),
            json={"rtt": rtt_ms},
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            verdict = data.get("verdict", "unknown")
            
            if verdict in ("suspicious", "compromised"):
                logger.warning(
                    "InterceptX: Session anomaly detected via RTT",
                    session_id=session_id,
                    rtt_ms=rtt_ms,
                    verdict=verdict
                )
            
            return True
        else:
            logger.debug(
                "InterceptX: RTT recording failed",
                session_id=session_id,
                status_code=response.status_code
            )
            return False
            
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return False
    except Exception as e:
        logger.debug("InterceptX: RTT feed error", error=str(e))
        return False


# ============================================================================
# Fingerprint Verification Feed
# ============================================================================

def verify_fingerprint(session_id: str, observed_fingerprint: str) -> Optional[Dict[str, Any]]:
    """
    Forward a fingerprint verification to InterceptX.
    
    InterceptX compares the observed fingerprint against the registered
    baseline and updates its anomaly score accordingly.
    
    Args:
        session_id: Session UUID
        observed_fingerprint: Currently observed peer fingerprint
    
    Returns:
        Dict with match result and verdict, or None on failure
    """
    if not _is_available():
        return None
    
    try:
        response = requests.post(
            _api_url(f"/sessions/{session_id}/verify"),
            json={"fingerprint": observed_fingerprint},
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if not data.get("fingerprint_match"):
                logger.warning(
                    "InterceptX: FINGERPRINT MISMATCH DETECTED",
                    session_id=session_id,
                    verdict=data.get("verdict")
                )
            
            return data
        
        return None
        
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return None
    except Exception as e:
        logger.debug("InterceptX: Fingerprint verify error", error=str(e))
        return None


# ============================================================================
# Session Detachment
# ============================================================================

def detach_session(session_id: str) -> bool:
    """
    Remove a session from InterceptX monitoring.
    
    Called when a session is completed, deleted, or expired.
    
    Args:
        session_id: Session UUID
    
    Returns:
        True if detached, False if failed
    """
    if not _is_available():
        return False
    
    try:
        response = requests.delete(
            _api_url(f"/sessions/{session_id}"),
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code in (200, 404):
            logger.info(
                "InterceptX: Session detached from monitoring",
                session_id=session_id
            )
            return True
        
        return False
        
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return False
    except Exception as e:
        logger.debug("InterceptX: Detach error", error=str(e))
        return False


# ============================================================================
# Session Verdict Check
# ============================================================================

def check_session(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Get the current InterceptX verdict for a session.
    
    Returns detailed monitoring status including:
    - verdict: OK / SUSPICIOUS / COMPROMISED
    - anomaly_score: 0.0 to 1.0
    - fingerprint_mismatches: count
    - timing_statistics: RTT analysis data
    
    Args:
        session_id: Session UUID
    
    Returns:
        Session status dict, or None if unavailable
    """
    if not _is_available():
        return None
    
    try:
        response = requests.get(
            _api_url(f"/sessions/{session_id}"),
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 200:
            return response.json()
        
        return None
        
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return None
    except Exception as e:
        logger.debug("InterceptX: Session check error", error=str(e))
        return None


def get_all_sessions() -> Optional[List[Dict[str, Any]]]:
    """
    Get all monitored sessions from InterceptX.
    
    Returns:
        List of session status dicts, or None if unavailable
    """
    if not _is_available():
        return None
    
    try:
        response = requests.get(
            _api_url("/sessions"),
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 200:
            return response.json()
        
        return None
        
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return None
    except Exception as e:
        logger.debug("InterceptX: List sessions error", error=str(e))
        return None


def get_stats() -> Optional[Dict[str, Any]]:
    """
    Get aggregated InterceptX statistics.
    
    Returns:
        Stats dict with counts of OK / SUSPICIOUS / COMPROMISED sessions
    """
    if not _is_available():
        return None
    
    try:
        response = requests.get(
            _api_url("/sessions/stats"),
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 200:
            return response.json()
        
        return None
        
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return None
    except Exception as e:
        logger.debug("InterceptX: Stats error", error=str(e))
        return None


# ============================================================================
# Health Check
# ============================================================================

def health_check() -> Dict[str, Any]:
    """
    Check InterceptX service health.
    
    Returns:
        Dict with status (healthy/unhealthy) and details
    """
    if not INTERCEPTX_ENABLED:
        return {
            "status": "disabled",
            "message": "InterceptX integration is disabled",
            "url": INTERCEPTX_BASE_URL
        }
    
    if requests is None:
        return {
            "status": "unavailable",
            "message": "requests library not installed",
            "url": INTERCEPTX_BASE_URL
        }
    
    try:
        response = requests.get(
            f"{INTERCEPTX_BASE_URL}/health",
            timeout=INTERCEPTX_TIMEOUT
        )
        
        if response.status_code == 200:
            return {
                "status": "healthy",
                "message": "InterceptX is running",
                "url": INTERCEPTX_BASE_URL,
                "details": response.json()
            }
        else:
            return {
                "status": "unhealthy",
                "message": f"InterceptX returned status {response.status_code}",
                "url": INTERCEPTX_BASE_URL
            }
            
    except requests.exceptions.ConnectionError:
        return {
            "status": "unreachable",
            "message": "Cannot connect to InterceptX",
            "url": INTERCEPTX_BASE_URL
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "url": INTERCEPTX_BASE_URL
        }


# ============================================================================
# Fingerprint Generation Helper
# ============================================================================

def compute_session_fingerprint(
    session_id: str,
    public_key_hex: Optional[str] = None,
    sender_id: Optional[str] = None,
    receiver_email: Optional[str] = None
) -> str:
    """
    Compute a fingerprint for InterceptX registration.
    
    Creates a deterministic hash from available session data. This is used
    as the baseline fingerprint that InterceptX monitors for changes.
    
    Args:
        session_id: Session UUID
        public_key_hex: Hex-encoded public key (if available)
        sender_id: Sender's user ID
        receiver_email: Receiver's email address
    
    Returns:
        Hex-encoded SHA-256 fingerprint (truncated to 16 chars)
    """
    data = session_id
    
    if public_key_hex:
        data += public_key_hex
    if sender_id:
        data += sender_id
    if receiver_email:
        data += receiver_email
    
    return hashlib.sha256(data.encode()).hexdigest()[:16]


# ============================================================================
# Background RTT Feeder
# ============================================================================

class RTTFeeder:
    """
    Background thread that periodically generates and feeds RTT measurements
    to InterceptX for active Keybridge sessions.
    
    Uses simulated RTT based on response time of internal health checks.
    This provides a baseline timing pattern that InterceptX can monitor
    for anomalies (e.g., MITM relay adding latency).
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __init__(self):
        self._active_sessions: Dict[str, Dict] = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._session_lock = threading.Lock()
    
    @classmethod
    def get_instance(cls) -> "RTTFeeder":
        """Get singleton instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance
    
    def add_session(self, session_id: str, meta: Optional[Dict] = None):
        """Add a session to the RTT monitoring feed."""
        with self._session_lock:
            self._active_sessions[session_id] = {
                "added_at": time.time(),
                "meta": meta or {},
                "rtt_count": 0
            }
        
        # Start feeder thread if not running
        if not self._running:
            self.start()
    
    def remove_session(self, session_id: str):
        """Remove a session from RTT monitoring."""
        with self._session_lock:
            self._active_sessions.pop(session_id, None)
    
    def start(self):
        """Start the background RTT feeder."""
        if self._running:
            return
        
        if not INTERCEPTX_RTT_AUTO_FEED or not INTERCEPTX_ENABLED:
            return
        
        self._running = True
        self._thread = threading.Thread(
            target=self._feed_loop,
            daemon=True,
            name="interceptx-rtt-feeder"
        )
        self._thread.start()
        logger.info("InterceptX: RTT feeder started", interval=RTT_POLL_INTERVAL)
    
    def stop(self):
        """Stop the background RTT feeder."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None
    
    def _feed_loop(self):
        """Background loop that feeds RTT measurements."""
        while self._running:
            try:
                with self._session_lock:
                    session_ids = list(self._active_sessions.keys())
                
                for session_id in session_ids:
                    try:
                        # Measure RTT by timing a health check to InterceptX
                        start = time.time()
                        response = requests.get(
                            f"{INTERCEPTX_BASE_URL}/health",
                            timeout=INTERCEPTX_TIMEOUT
                        )
                        rtt_ms = (time.time() - start) * 1000
                        
                        if response.status_code == 200:
                            record_rtt(session_id, rtt_ms)
                            
                            with self._session_lock:
                                if session_id in self._active_sessions:
                                    self._active_sessions[session_id]["rtt_count"] += 1
                        
                    except Exception:
                        pass  # Non-fatal — skip this interval
                
            except Exception as e:
                logger.debug("InterceptX: RTT feeder loop error", error=str(e))
            
            time.sleep(RTT_POLL_INTERVAL)
    
    def get_status(self) -> Dict[str, Any]:
        """Get feeder status."""
        with self._session_lock:
            return {
                "running": self._running,
                "active_sessions": len(self._active_sessions),
                "session_ids": list(self._active_sessions.keys()),
                "interval_seconds": RTT_POLL_INTERVAL
            }


# ============================================================================
# Convenience: Lifecycle Hooks
# ============================================================================

def on_session_created(
    session_id: str,
    sender_id: str,
    receiver_email: str,
    public_key_hex: Optional[str] = None,
    approach: str = "oob"
):
    """
    Hook called when a Keybridge session is created.
    
    Registers the session with InterceptX and starts RTT monitoring.
    
    Args:
        session_id: New session UUID
        sender_id: Sender user ID
        receiver_email: Receiver email
        public_key_hex: Sender's DH public key (hex)
        approach: Session approach ('oob', 'server', 'fingerprint')
    """
    fingerprint = compute_session_fingerprint(
        session_id=session_id,
        public_key_hex=public_key_hex,
        sender_id=sender_id,
        receiver_email=receiver_email
    )
    
    success = register_session(
        session_id=session_id,
        peer_fingerprint=fingerprint,
        params={
            "approach": approach,
            "sender_id": sender_id,
            "receiver_email": receiver_email,
            "registered_at": datetime.now(timezone.utc).isoformat()
        }
    )
    
    if success:
        # Start RTT monitoring for this session
        feeder = RTTFeeder.get_instance()
        feeder.add_session(session_id, {
            "sender_id": sender_id,
            "approach": approach
        })
    
    return success


def on_session_joined(
    session_id: str,
    receiver_id: str,
    fingerprint: Optional[str] = None
):
    """
    Hook called when a receiver joins a Keybridge session.
    
    Updates InterceptX with the receiver's fingerprint if available,
    and ensures RTT monitoring is active.
    
    Args:
        session_id: Session UUID
        receiver_id: Receiver user ID
        fingerprint: Receiver's fingerprint (optional)
    """
    if fingerprint:
        verify_fingerprint(session_id, fingerprint)
    
    # Ensure RTT monitoring is active
    feeder = RTTFeeder.get_instance()
    feeder.add_session(session_id, {"receiver_id": receiver_id})


def on_session_activated(session_id: str, receiver_id: str):
    """
    Hook called when a session transitions to ACTIVE state.
    
    Ensures the session is registered with InterceptX and
    RTT monitoring is running.
    """
    feeder = RTTFeeder.get_instance()
    feeder.add_session(session_id, {
        "receiver_id": receiver_id,
        "activated_at": datetime.now(timezone.utc).isoformat()
    })


def on_session_completed(session_id: str):
    """
    Hook called when a session is completed.
    
    Detaches the session from InterceptX monitoring and
    stops RTT feed.
    """
    feeder = RTTFeeder.get_instance()
    feeder.remove_session(session_id)
    detach_session(session_id)


def on_session_deleted(session_id: str):
    """
    Hook called when a session is deleted.
    
    Same as completion — detach from InterceptX.
    """
    feeder = RTTFeeder.get_instance()
    feeder.remove_session(session_id)
    detach_session(session_id)


def on_session_suspended(session_id: str):
    """
    Hook called when a session is suspended.
    
    Keeps the session registered in InterceptX (for audit trail)
    but stops feeding RTT data.
    """
    feeder = RTTFeeder.get_instance()
    feeder.remove_session(session_id)


def on_session_expired(session_id: str):
    """
    Hook called when a session expires.
    
    Detaches from InterceptX monitoring.
    """
    feeder = RTTFeeder.get_instance()
    feeder.remove_session(session_id)
    detach_session(session_id)
