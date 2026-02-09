"""
KeyBridge Bridge Service

Provides seamless integration between InterceptX monitoring and KeyBridge
secure communication sessions. All calls are non-blocking and fail-safe —
KeyBridge being unavailable never impacts InterceptX operations.

Integration points:
    - Fetch active KeyBridge sessions → display in InterceptX dashboard
    - Sync KeyBridge sessions → auto-register for InterceptX monitoring
    - Health check → verify KeyBridge service availability
    - Session details → enrich InterceptX verdicts with KeyBridge metadata
    - Suspend sessions → when InterceptX detects COMPROMISED, notify KeyBridge

Architecture:
    InterceptX (FastAPI + SQLAlchemy) ──HTTP──► KeyBridge (Flask + psycopg2)
    Port 8001                                   Port 5000
"""

import os
import time
import threading
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)

# ============================================================================
# Configuration
# ============================================================================

KEYBRIDGE_BASE_URL = os.getenv("KEYBRIDGE_URL", "http://localhost:5000")
KEYBRIDGE_TIMEOUT = int(os.getenv("KEYBRIDGE_TIMEOUT", "5"))
KEYBRIDGE_ENABLED = os.getenv("KEYBRIDGE_ENABLED", "true").lower() in ("true", "1", "yes")
KEYBRIDGE_AUTO_SYNC = os.getenv("KEYBRIDGE_AUTO_SYNC", "true").lower() in ("true", "1", "yes")
KEYBRIDGE_SYNC_INTERVAL = int(os.getenv("KEYBRIDGE_SYNC_INTERVAL", "15"))  # seconds


def _api_url(path: str) -> str:
    """Construct full KeyBridge API URL."""
    return f"{KEYBRIDGE_BASE_URL}{path}"


def _is_available() -> bool:
    """Check if KeyBridge integration is enabled and httpx is available."""
    if not KEYBRIDGE_ENABLED:
        return False
    if httpx is None:
        logger.warning("KeyBridge bridge disabled: 'httpx' library not installed")
        return False
    return True


# ============================================================================
# Health Check
# ============================================================================

def health_check() -> Dict[str, Any]:
    """
    Check KeyBridge service health.

    Returns:
        Dict with status (healthy/unhealthy) and details
    """
    if not KEYBRIDGE_ENABLED:
        return {
            "status": "disabled",
            "message": "KeyBridge integration is disabled",
            "url": KEYBRIDGE_BASE_URL
        }

    if httpx is None:
        return {
            "status": "unavailable",
            "message": "httpx library not installed",
            "url": KEYBRIDGE_BASE_URL
        }

    try:
        response = httpx.get(
            _api_url("/health"),
            timeout=KEYBRIDGE_TIMEOUT
        )

        if response.status_code == 200:
            return {
                "status": "healthy",
                "message": "KeyBridge is running",
                "url": KEYBRIDGE_BASE_URL,
                "details": response.json()
            }
        else:
            return {
                "status": "unhealthy",
                "message": f"KeyBridge returned status {response.status_code}",
                "url": KEYBRIDGE_BASE_URL
            }

    except httpx.ConnectError:
        return {
            "status": "unreachable",
            "message": "Cannot connect to KeyBridge",
            "url": KEYBRIDGE_BASE_URL
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "url": KEYBRIDGE_BASE_URL
        }


# ============================================================================
# InterceptX Health (for KeyBridge to verify)
# ============================================================================

def get_interceptx_health() -> Dict[str, Any]:
    """
    Get InterceptX's own health status for bridge reporting.

    Returns:
        Dict with InterceptX status
    """
    return {
        "status": "healthy",
        "service": "interceptx-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "keybridge_bridge": "active" if KEYBRIDGE_ENABLED else "disabled"
    }


# ============================================================================
# Fetch KeyBridge Sessions
# ============================================================================

def get_keybridge_sessions(auth_token: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
    """
    Fetch all monitored sessions from KeyBridge's InterceptX endpoint.

    KeyBridge has /interceptx/sessions which returns sessions registered
    in InterceptX monitoring via the bridge. This pulls those back.

    Args:
        auth_token: Optional KeyBridge JWT token for authenticated endpoints

    Returns:
        List of session dicts, or None if unavailable
    """
    if not _is_available():
        return None

    try:
        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        response = httpx.get(
            _api_url("/interceptx/sessions"),
            headers=headers,
            timeout=KEYBRIDGE_TIMEOUT
        )

        if response.status_code == 200:
            return response.json()

        logger.debug(
            "KeyBridge: Failed to fetch sessions",
            status_code=response.status_code
        )
        return None

    except (httpx.ConnectError, httpx.TimeoutException):
        logger.debug("KeyBridge: Service unavailable (sessions fetch skipped)")
        return None
    except Exception as e:
        logger.debug(f"KeyBridge: Sessions fetch error: {e}")
        return None


def get_keybridge_session_detail(
    session_id: str,
    auth_token: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Get detailed InterceptX monitoring info for a specific KeyBridge session.

    Args:
        session_id: KeyBridge session UUID
        auth_token: Optional JWT token

    Returns:
        Session detail dict, or None if unavailable
    """
    if not _is_available():
        return None

    try:
        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        response = httpx.get(
            _api_url(f"/interceptx/sessions/{session_id}"),
            headers=headers,
            timeout=KEYBRIDGE_TIMEOUT
        )

        if response.status_code == 200:
            return response.json()

        return None

    except (httpx.ConnectError, httpx.TimeoutException):
        return None
    except Exception as e:
        logger.debug(f"KeyBridge: Session detail error: {e}")
        return None


def get_keybridge_stats(auth_token: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Get aggregated InterceptX statistics from KeyBridge.

    Args:
        auth_token: Optional JWT token

    Returns:
        Stats dict with OK/SUSPICIOUS/COMPROMISED counts
    """
    if not _is_available():
        return None

    try:
        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        response = httpx.get(
            _api_url("/interceptx/stats"),
            headers=headers,
            timeout=KEYBRIDGE_TIMEOUT
        )

        if response.status_code == 200:
            return response.json()

        return None

    except (httpx.ConnectError, httpx.TimeoutException):
        return None
    except Exception as e:
        logger.debug(f"KeyBridge: Stats error: {e}")
        return None


def get_keybridge_feeder_status(auth_token: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Get RTT feeder status from KeyBridge.

    Args:
        auth_token: Optional JWT token

    Returns:
        Feeder status dict
    """
    if not _is_available():
        return None

    try:
        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        response = httpx.get(
            _api_url("/interceptx/feeder/status"),
            headers=headers,
            timeout=KEYBRIDGE_TIMEOUT
        )

        if response.status_code == 200:
            return response.json()

        return None

    except (httpx.ConnectError, httpx.TimeoutException):
        return None
    except Exception as e:
        logger.debug(f"KeyBridge: Feeder status error: {e}")
        return None


# ============================================================================
# Session Suspension (InterceptX → KeyBridge)
# ============================================================================

def suspend_keybridge_session(
    session_id: str,
    reason: str = "InterceptX: COMPROMISED verdict detected",
    auth_token: Optional[str] = None
) -> bool:
    """
    Request KeyBridge to suspend a session flagged as COMPROMISED.

    This is InterceptX's active response capability — when a session is
    determined to be compromised (fingerprint mismatch, timing anomaly),
    InterceptX can instruct KeyBridge to suspend it.

    Args:
        session_id: KeyBridge session UUID
        reason: Suspension reason
        auth_token: KeyBridge JWT token (required for authenticated endpoints)

    Returns:
        True if suspended, False if failed
    """
    if not _is_available():
        return False

    try:
        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        response = httpx.post(
            _api_url(f"/sessions/{session_id}/suspend"),
            json={"reason": reason},
            headers=headers,
            timeout=KEYBRIDGE_TIMEOUT
        )

        if response.status_code == 200:
            logger.warning(
                f"KeyBridge: Session suspended by InterceptX",
                extra={"session_id": session_id, "reason": reason}
            )
            return True

        logger.debug(
            f"KeyBridge: Suspend request failed with status {response.status_code}"
        )
        return False

    except (httpx.ConnectError, httpx.TimeoutException):
        logger.debug("KeyBridge: Service unavailable (suspend skipped)")
        return False
    except Exception as e:
        logger.debug(f"KeyBridge: Suspend error: {e}")
        return False


# ============================================================================
# Session Sync — Auto-register KeyBridge Sessions to InterceptX
# ============================================================================

def sync_sessions_from_keybridge(auth_token: Optional[str] = None) -> Dict[str, Any]:
    """
    Pull active sessions from KeyBridge and register any new ones
    in InterceptX for monitoring.

    This enables automatic discovery — when sessions are created in
    KeyBridge, InterceptX picks them up on the next sync cycle.

    Args:
        auth_token: Optional JWT token for KeyBridge

    Returns:
        Dict with sync results (imported, skipped, errors)
    """
    from app.services import interceptx_service

    result = {
        "synced_at": datetime.now(timezone.utc).isoformat(),
        "imported": 0,
        "already_monitored": 0,
        "errors": 0,
        "keybridge_total": 0,
        "details": []
    }

    sessions = get_keybridge_sessions(auth_token)

    if sessions is None:
        result["status"] = "keybridge_unavailable"
        return result

    result["keybridge_total"] = len(sessions)

    for session in sessions:
        session_id = session.get("id") or session.get("session_id")
        if not session_id:
            result["errors"] += 1
            continue

        try:
            if interceptx_service.is_attached(session_id):
                result["already_monitored"] += 1
                continue

            # Use whatever fingerprint data is available
            fingerprint = (
                session.get("peer_fingerprint")
                or session.get("fingerprint")
                or f"kb-{session_id[:8]}"
            )

            success = interceptx_service.register_session(
                session_id=session_id,
                peer_fingerprint=fingerprint,
                params={
                    "source": "keybridge_sync",
                    "synced_at": datetime.now(timezone.utc).isoformat(),
                    "verdict": session.get("verdict", "unknown"),
                    "anomaly_score": session.get("anomaly_score", 0.0)
                }
            )

            if success:
                result["imported"] += 1
                result["details"].append({
                    "session_id": session_id,
                    "action": "imported"
                })
            else:
                result["already_monitored"] += 1

        except Exception as e:
            result["errors"] += 1
            logger.debug(f"KeyBridge: Sync error for session {session_id}: {e}")

    result["status"] = "completed"
    return result


# ============================================================================
# Combined View — Merge KeyBridge + InterceptX Data
# ============================================================================

def get_combined_session_view(
    session_id: str,
    auth_token: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Get a unified view combining InterceptX monitoring data with
    KeyBridge session metadata.

    Args:
        session_id: Session UUID
        auth_token: Optional JWT token

    Returns:
        Combined session view dict, or None if unavailable
    """
    from app.services import interceptx_service

    combined = {
        "session_id": session_id,
        "interceptx": None,
        "keybridge": None,
        "combined_verdict": "unknown"
    }

    # Get InterceptX monitoring data
    try:
        if interceptx_service.is_attached(session_id):
            status = interceptx_service.get_session_status(session_id)
            timing = interceptx_service.get_timing_statistics(session_id)
            combined["interceptx"] = {
                "verdict": status.get("verdict", "unknown")
                    if isinstance(status.get("verdict"), str)
                    else status.get("verdict", {}).value if hasattr(status.get("verdict"), "value") else "unknown",
                "anomaly_score": status.get("anomaly_score", 0.0),
                "fingerprint_mismatches": status.get("fingerprint_mismatches", 0),
                "timing_samples": status.get("timing_samples", 0),
                "timing_statistics": timing,
                "explanation": status.get("explanation", "")
            }
            combined["combined_verdict"] = combined["interceptx"]["verdict"]
    except Exception as e:
        logger.debug(f"KeyBridge bridge: InterceptX lookup error: {e}")

    # Get KeyBridge session data
    try:
        kb_data = get_keybridge_session_detail(session_id, auth_token)
        if kb_data:
            combined["keybridge"] = kb_data
    except Exception as e:
        logger.debug(f"KeyBridge bridge: KeyBridge lookup error: {e}")

    return combined


# ============================================================================
# Background Session Sync Worker
# ============================================================================

class KeyBridgeSyncWorker:
    """
    Background thread that periodically syncs KeyBridge sessions
    into InterceptX monitoring.

    Discovers new Keybridge sessions automatically and registers
    them for monitoring without manual intervention.
    """

    _instance = None
    _lock = threading.Lock()

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_sync: Optional[str] = None
        self._sync_count = 0
        self._last_result: Optional[Dict] = None

    @classmethod
    def get_instance(cls) -> "KeyBridgeSyncWorker":
        """Get singleton instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def start(self):
        """Start the background sync worker."""
        if self._running:
            return

        if not KEYBRIDGE_AUTO_SYNC or not KEYBRIDGE_ENABLED:
            logger.info("KeyBridge sync worker disabled by configuration")
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._sync_loop,
            daemon=True,
            name="keybridge-sync-worker"
        )
        self._thread.start()
        logger.info(
            f"KeyBridge sync worker started (interval: {KEYBRIDGE_SYNC_INTERVAL}s)"
        )

    def stop(self):
        """Stop the background sync worker."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    def _sync_loop(self):
        """Background loop that syncs sessions."""
        while self._running:
            try:
                result = sync_sessions_from_keybridge()
                self._last_sync = datetime.now(timezone.utc).isoformat()
                self._sync_count += 1
                self._last_result = result

                if result.get("imported", 0) > 0:
                    logger.info(
                        f"KeyBridge sync: imported {result['imported']} new sessions"
                    )

            except Exception as e:
                logger.debug(f"KeyBridge sync worker error: {e}")

            time.sleep(KEYBRIDGE_SYNC_INTERVAL)

    def get_status(self) -> Dict[str, Any]:
        """Get sync worker status."""
        return {
            "running": self._running,
            "enabled": KEYBRIDGE_AUTO_SYNC and KEYBRIDGE_ENABLED,
            "sync_interval_seconds": KEYBRIDGE_SYNC_INTERVAL,
            "total_syncs": self._sync_count,
            "last_sync": self._last_sync,
            "last_result": self._last_result,
            "keybridge_url": KEYBRIDGE_BASE_URL
        }


# ============================================================================
# Lifecycle Hooks (called by InterceptX service layer)
# ============================================================================

def on_verdict_changed(
    session_id: str,
    old_verdict: str,
    new_verdict: str,
    anomaly_score: float
):
    """
    Hook called when a session's verdict changes.

    If verdict escalates to COMPROMISED, optionally auto-suspend
    the session in KeyBridge.

    Args:
        session_id: Session UUID
        old_verdict: Previous verdict
        new_verdict: New verdict
        anomaly_score: Current anomaly score
    """
    auto_suspend = os.getenv("KEYBRIDGE_AUTO_SUSPEND", "false").lower() in ("true", "1", "yes")

    if new_verdict == "compromised" and auto_suspend:
        logger.warning(
            f"KeyBridge: Auto-suspending COMPROMISED session {session_id}"
        )
        suspend_keybridge_session(
            session_id=session_id,
            reason=f"InterceptX auto-suspend: verdict escalated to COMPROMISED "
                   f"(anomaly_score={anomaly_score:.2f})"
        )


def on_fingerprint_mismatch(session_id: str, mismatches: int):
    """
    Hook called when a fingerprint mismatch is detected.

    Args:
        session_id: Session UUID
        mismatches: Total mismatch count
    """
    logger.warning(
        f"KeyBridge bridge: Fingerprint mismatch detected for {session_id} "
        f"(total mismatches: {mismatches})"
    )
