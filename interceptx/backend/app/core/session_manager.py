"""
InterceptX Session Binder

Responsible for attaching InterceptX to KeyBridge sessions.
Initializes session state, stores baseline fingerprints, and maintains
a registry of monitored sessions. Thread-safe for concurrent access.
"""

import time
from typing import Dict, Optional
from threading import Lock

from app.core.models import SessionState, TimingWindow


class SessionRegistry:
    """
    Thread-safe registry of monitored sessions.
    
    Maintains a mapping from session_id to SessionState.
    Does NOT modify KeyBridge internals or cryptographic state.
    """
    
    def __init__(self):
        """Initialize empty registry with thread lock."""
        self._sessions: Dict[str, SessionState] = {}
        self._lock = Lock()
    
    def register_session(
        self,
        session_id: str,
        fingerprint: str,
        window_size: int = 50
    ) -> SessionState:
        """
        Register a new session for monitoring.
        
        Creates a SessionState and stores it in the registry.
        If session already exists, raises an error.
        
        Args:
            session_id: Unique session identifier
            fingerprint: Session fingerprint (short hash)
            window_size: Size of RTT sliding window (default 50)
        
        Returns:
            Newly created SessionState
        
        Raises:
            ValueError: If session_id or fingerprint is empty
            RuntimeError: If session already registered
        """
        if not session_id:
            raise ValueError("session_id cannot be empty")
        if not fingerprint:
            raise ValueError("fingerprint cannot be empty")
        
        with self._lock:
            if session_id in self._sessions:
                raise RuntimeError(f"Session {session_id} already registered")
            
            state = SessionState(
                session_id=session_id,
                fingerprint=fingerprint,
                start_time=time.time(),
                timing_window=TimingWindow(max_size=window_size)
            )
            
            self._sessions[session_id] = state
            return state
    
    def get_session(self, session_id: str) -> Optional[SessionState]:
        """
        Retrieve session state by ID.
        
        Args:
            session_id: Session identifier
        
        Returns:
            SessionState if found, None otherwise
        """
        with self._lock:
            return self._sessions.get(session_id)
    
    def session_exists(self, session_id: str) -> bool:
        """
        Check if session is registered.
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if session is registered, False otherwise
        """
        with self._lock:
            return session_id in self._sessions
    
    def remove_session(self, session_id: str) -> bool:
        """
        Remove a session from the registry.
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if session was removed, False if not found
        """
        with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                return True
            return False
    
    def get_all_session_ids(self) -> list:
        """
        Get list of all registered session IDs.
        
        Returns:
            List of session IDs
        """
        with self._lock:
            return list(self._sessions.keys())
    
    def get_session_count(self) -> int:
        """
        Get total number of registered sessions.
        
        Returns:
            Count of active sessions
        """
        with self._lock:
            return len(self._sessions)


# Global registry instance
_global_registry = SessionRegistry()


def register_session(
    session_id: str,
    fingerprint: str,
    params: Optional[dict] = None
) -> SessionState:
    """
    Register a session for monitoring (public API).
    
    This is the main entry point for attaching InterceptX to a session.
    Delegates to the global registry.
    
    Args:
        session_id: Unique session identifier from KeyBridge
        fingerprint: Session fingerprint (e.g., hash of public key)
        params: Optional parameters (e.g., {"window_size": 100})
    
    Returns:
        SessionState object for the registered session
    
    Raises:
        ValueError: Invalid input
        RuntimeError: Session already registered
    """
    window_size = 50  # default
    if params and "window_size" in params:
        window_size = params["window_size"]
        if window_size <= 0:
            raise ValueError("window_size must be positive")
    
    return _global_registry.register_session(
        session_id=session_id,
        fingerprint=fingerprint,
        window_size=window_size
    )


def get_session(session_id: str) -> Optional[SessionState]:
    """
    Retrieve a registered session by ID.
    
    Args:
        session_id: Session identifier
    
    Returns:
        SessionState if found, None otherwise
    """
    return _global_registry.get_session(session_id)


def session_exists(session_id: str) -> bool:
    """
    Check if a session is registered.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if registered, False otherwise
    """
    return _global_registry.session_exists(session_id)


def remove_session(session_id: str) -> bool:
    """
    Remove a session from monitoring.
    
    Args:
        session_id: Session identifier
    
    Returns:
        True if removed, False if not found
    """
    return _global_registry.remove_session(session_id)


def get_registry() -> SessionRegistry:
    """
    Get the global session registry instance.
    
    For advanced use cases or testing.
    
    Returns:
        Global SessionRegistry instance
    """
    return _global_registry
