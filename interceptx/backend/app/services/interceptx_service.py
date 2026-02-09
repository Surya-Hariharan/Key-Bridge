"""
InterceptX Service Layer

Public API for session monitoring functionality.
This is the main interface for interacting with InterceptX.
"""

from typing import Optional, Dict, List
from app.core import session_manager, timing_analyzer, fingerprint_verifier, verdict_engine
from app.core.models import Verdict

try:
    from app.services import keybridge_bridge
except ImportError:
    keybridge_bridge = None


class InterceptXService:
    """Main service class for InterceptX session monitoring."""
    
    def __init__(self):
        """Initialize the service with core components."""
        self.session_registry = session_manager.SessionRegistry()
    
    def register_session(
        self,
        session_id: str,
        peer_fingerprint: str,
        params: Optional[dict] = None
    ) -> bool:
        """
        Register a new session for monitoring.
        
        Args:
            session_id: Unique session identifier
            peer_fingerprint: Hash/fingerprint of peer's identity
            params: Optional configuration parameters
        
        Returns:
            True if successful, False if session already exists
        
        Raises:
            ValueError: Invalid input parameters
        """
        try:
            window_size = params.get('window_size', 50) if params else 50
            self.session_registry.register_session(
                session_id,
                peer_fingerprint,
                window_size
            )
            return True
        except RuntimeError:
            return False
    
    def record_rtt(self, session_id: str, rtt_ms: float) -> None:
        """
        Record RTT measurement for a session.
        
        Args:
            session_id: Session identifier
            rtt_ms: Round-trip time in milliseconds
        
        Raises:
            ValueError: Negative RTT or invalid session
        """
        session_state = self.session_registry.get_session(session_id)
        if not session_state:
            raise ValueError(f"Session {session_id} not found")
        
        timing_analyzer.record_rtt(session_state, rtt_ms)
    
    def verify_fingerprint(
        self,
        session_id: str,
        observed_fingerprint: str
    ) -> bool:
        """
        Verify peer fingerprint matches expected value.
        
        Args:
            session_id: Session identifier
            observed_fingerprint: Currently observed fingerprint
        
        Returns:
            True if fingerprint matches, False if mismatch
        
        Raises:
            ValueError: Invalid session
        """
        session_state = self.session_registry.get_session(session_id)
        if not session_state:
            raise ValueError(f"Session {session_id} not found")
        
        result = fingerprint_verifier.verify_fingerprint(
            session_state,
            observed_fingerprint
        )
    
        # === KeyBridge Integration: Notify on fingerprint mismatch ===
        try:
            if keybridge_bridge and not result:
                keybridge_bridge.on_fingerprint_mismatch(
                    session_id=session_id,
                    mismatches=session_state.fingerprint_mismatches
                )
        except Exception:
            pass  # Non-fatal
        
        return result
    
    def check_session(self, session_id: str) -> Verdict:
        """
        Get current verdict for a session.
        
        Args:
            session_id: Session identifier
        
        Returns:
            Verdict enum (OK, SUSPICIOUS, or COMPROMISED)
        
        Raises:
            ValueError: Invalid session
        """
        session_state = self.session_registry.get_session(session_id)
        if not session_state:
            raise ValueError(f"Session {session_id} not found")
        
        old_verdict = session_state.verdict
        new_verdict = verdict_engine.compute_verdict(session_state)
        
        # === KeyBridge Integration: Notify on verdict change ===
        try:
            if keybridge_bridge and old_verdict != new_verdict:
                keybridge_bridge.on_verdict_changed(
                    session_id=session_id,
                    old_verdict=old_verdict.value,
                    new_verdict=new_verdict.value,
                    anomaly_score=session_state.anomaly_score
                )
        except Exception:
            pass  # Non-fatal
        
        return new_verdict
    
    def get_session_status(self, session_id: str) -> Dict:
        """
        Get detailed status information for a session.
        
        Args:
            session_id: Session identifier
        
        Returns:
            Dictionary with session status details
        
        Raises:
            ValueError: Invalid session
        """
        session_state = self.session_registry.get_session(session_id)
        if not session_state:
            raise ValueError(f"Session {session_id} not found")
        
        verdict = verdict_engine.compute_verdict(session_state)
        score = verdict_engine.compute_anomaly_score(session_state)
        explanation = verdict_engine.explain_verdict(session_state)
        
        return {
            'verdict': verdict,
            'anomaly_score': score,
            'fingerprint_mismatches': session_state.fingerprint_mismatches,
            'timing_samples': len(session_state.timing_window.samples),
            'explanation': explanation
        }
    
    def get_timing_statistics(self, session_id: str) -> Dict:
        """
        Get timing statistics for a session.
        
        Args:
            session_id: Session identifier
        
        Returns:
            Dictionary with timing statistics
        
        Raises:
            ValueError: Invalid session
        """
        session_state = self.session_registry.get_session(session_id)
        if not session_state:
            raise ValueError(f"Session {session_id} not found")
        
        return timing_analyzer.get_statistics(session_state)
    
    def detach_session(self, session_id: str) -> bool:
        """
        Remove session from monitoring.
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if successful, False if session not found
        """
        return self.session_registry.remove_session(session_id)
    
    def is_attached(self, session_id: str) -> bool:
        """
        Check if session is currently being monitored.
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if session is attached, False otherwise
        """
        return self.session_registry.session_exists(session_id)
    
    def list_sessions(self) -> List[str]:
        """
        Get list of all monitored session IDs.
        
        Returns:
            List of session IDs
        """
        return self.session_registry.get_all_session_ids()
    
    def session_count(self) -> int:
        """
        Get count of monitored sessions.
        
        Returns:
            Number of active sessions
        """
        return self.session_registry.get_session_count()


# Global service instance
_service = InterceptXService()


# Public API functions
def register_session(session_id: str, peer_fingerprint: str, params: Optional[dict] = None) -> bool:
    """Register a new session for monitoring."""
    return _service.register_session(session_id, peer_fingerprint, params)


def record_rtt(session_id: str, rtt_ms: float) -> None:
    """Record RTT measurement for a session."""
    _service.record_rtt(session_id, rtt_ms)


def verify_fingerprint(session_id: str, observed_fingerprint: str) -> bool:
    """Verify peer fingerprint matches expected value."""
    return _service.verify_fingerprint(session_id, observed_fingerprint)


def check_session(session_id: str) -> Verdict:
    """Get current verdict for a session."""
    return _service.check_session(session_id)


def get_session_status(session_id: str) -> Dict:
    """Get detailed status information for a session."""
    return _service.get_session_status(session_id)


def get_timing_statistics(session_id: str) -> Dict:
    """Get timing statistics for a session."""
    return _service.get_timing_statistics(session_id)


def detach_session(session_id: str) -> bool:
    """Remove session from monitoring."""
    return _service.detach_session(session_id)


def is_attached(session_id: str) -> bool:
    """Check if session is currently being monitored."""
    return _service.is_attached(session_id)


def list_sessions() -> List[str]:
    """Get list of all monitored session IDs."""
    return _service.list_sessions()


def session_count() -> int:
    """Get count of monitored sessions."""
    return _service.session_count()
