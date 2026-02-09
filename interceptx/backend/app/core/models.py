"""
InterceptX Data Models

Defines lightweight, serializable data structures for passive session monitoring.
No cryptographic operations. No network I/O. Pure data containers.
"""

from enum import Enum
from typing import Optional, List
from dataclasses import dataclass, field
from collections import deque


class Verdict(Enum):
    """
    Final verdict on session integrity.
    
    OK: Session appears normal
    SUSPICIOUS: Weak anomaly detected, warrants attention
    COMPROMISED: Strong evidence of tampering or MITM
    """
    OK = "ok"
    SUSPICIOUS = "suspicious"
    COMPROMISED = "compromised"


@dataclass
class TimingWindow:
    """
    Fixed-size sliding window for RTT samples.
    
    Stores recent round-trip times and computes running statistics
    without external dependencies. Used for detecting timing drift
    that may indicate relay attacks or MITM proxies.
    
    Attributes:
        max_size: Maximum number of RTT samples to retain
        samples: Deque of recent RTT measurements in milliseconds
    """
    max_size: int = 50
    samples: deque = field(default_factory=deque)
    
    def __post_init__(self):
        """Initialize samples as a fixed-size deque."""
        if not isinstance(self.samples, deque):
            self.samples = deque(self.samples, maxlen=self.max_size)
        else:
            # If already a deque, ensure maxlen is set
            if self.samples.maxlen != self.max_size:
                self.samples = deque(self.samples, maxlen=self.max_size)
    
    def add_sample(self, rtt_ms: float) -> None:
        """
        Add a new RTT sample to the window.
        
        Args:
            rtt_ms: Round-trip time in milliseconds
        """
        if rtt_ms < 0:
            raise ValueError("RTT cannot be negative")
        self.samples.append(rtt_ms)
    
    def get_mean(self) -> Optional[float]:
        """
        Compute mean RTT over current window.
        
        Returns:
            Mean RTT in milliseconds, or None if no samples
        """
        if not self.samples:
            return None
        return sum(self.samples) / len(self.samples)
    
    def get_variance(self) -> Optional[float]:
        """
        Compute variance of RTT over current window.
        
        Uses population variance (not sample variance) for simplicity.
        
        Returns:
            Variance in ms², or None if insufficient samples
        """
        if len(self.samples) < 2:
            return None
        
        mean = self.get_mean()
        if mean is None:
            return None
        
        squared_diffs = [(x - mean) ** 2 for x in self.samples]
        return sum(squared_diffs) / len(self.samples)
    
    def get_std_dev(self) -> Optional[float]:
        """
        Compute standard deviation of RTT.
        
        Returns:
            Standard deviation in ms, or None if insufficient samples
        """
        variance = self.get_variance()
        if variance is None:
            return None
        return variance ** 0.5
    
    def get_sample_count(self) -> int:
        """Return number of samples currently in window."""
        return len(self.samples)
    
    def is_full(self) -> bool:
        """Check if window is at maximum capacity."""
        return len(self.samples) >= self.max_size


@dataclass
class SessionState:
    """
    Lightweight state container for a monitored session.
    
    Tracks session identification, fingerprint, timing data,
    and anomaly scoring. Does NOT store cryptographic material
    or session keys. Read-only with respect to KeyBridge internals.
    
    Attributes:
        session_id: Unique identifier for the session
        fingerprint: Short hash representing session identity
        start_time: Timestamp when session was registered (seconds since epoch)
        timing_window: RTT sample window and statistics
        anomaly_score: Cumulative anomaly score (0.0 = clean, 1.0 = max suspicion)
        verdict: Current evaluation verdict
        fingerprint_mismatches: Count of fingerprint inconsistencies
    """
    session_id: str
    fingerprint: str
    start_time: float
    timing_window: TimingWindow = field(default_factory=TimingWindow)
    anomaly_score: float = 0.0
    verdict: Verdict = Verdict.OK
    fingerprint_mismatches: int = 0
    
    def __post_init__(self):
        """Validate session state invariants."""
        if not self.session_id:
            raise ValueError("session_id cannot be empty")
        if not self.fingerprint:
            raise ValueError("fingerprint cannot be empty")
        if self.start_time <= 0:
            raise ValueError("start_time must be positive")
        if not (0.0 <= self.anomaly_score <= 1.0):
            raise ValueError("anomaly_score must be in range [0.0, 1.0]")
    
    def to_dict(self) -> dict:
        """
        Serialize session state to dictionary.
        
        Returns:
            Dictionary representation suitable for logging or persistence
        """
        return {
            "session_id": self.session_id,
            "fingerprint": self.fingerprint,
            "start_time": self.start_time,
            "timing_samples": list(self.timing_window.samples),
            "timing_mean": self.timing_window.get_mean(),
            "timing_variance": self.timing_window.get_variance(),
            "anomaly_score": self.anomaly_score,
            "verdict": self.verdict.value,
            "fingerprint_mismatches": self.fingerprint_mismatches,
        }
