# InterceptX Integration Guide

## Quick Reference

### File Structure Created

```
keybridge/
├── interceptx/                        # Core implementation (private)
│   ├── __init__.py                    # Module exports
│   ├── models.py                      # Data structures
│   ├── binder.py                      # Session registry
│   ├── timing.py                      # RTT analysis
│   ├── consistency.py                 # Fingerprint verification
│   ├── decision.py                    # Verdict computation
│   ├── README.md                      # Comprehensive documentation
│   └── interceptx_demo.py             # Demonstration script
│
└── interfaces/                        # Public API (use this)
    ├── __init__.py                    # Package init
    └── interceptx_api.py              # Public API functions
```

---

## Integration Points

### 1. Session Establishment

When KeyBridge establishes a new session, attach InterceptX:

```python
from keybridge.interfaces import interceptx_api

def establish_session(session_id, peer_public_key):
    """Called when KeyBridge establishes a new session."""
    
    # Compute fingerprint from peer's public key
    fingerprint = hash_public_key(peer_public_key)
    
    # Attach InterceptX monitoring
    interceptx_api.attach_session(
        session_id=session_id,
        fingerprint=fingerprint,
        params={"window_size": 50}  # Optional config
    )
    
    # Continue with normal session setup
    ...
```

### 2. Message Exchange

After each request-response cycle, report RTT:

```python
def send_message(session_id, message):
    """Send message and measure RTT."""
    
    # Measure RTT
    start_time = time.time()
    response = transport.send_and_receive(message)
    rtt_ms = (time.time() - start_time) * 1000
    
    # Report to InterceptX
    interceptx_api.observe_rtt(session_id, rtt_ms)
    
    return response
```

### 3. Periodic Evaluation

Evaluate session health before critical operations:

```python
def perform_critical_operation(session_id, data):
    """Perform sensitive operation with security check."""
    
    # Evaluate session before proceeding
    verdict = interceptx_api.evaluate(session_id)
    
    if verdict == "compromised":
        terminate_session(session_id)
        raise SecurityError("Session compromised - MITM detected")
    
    if verdict == "suspicious":
        log_warning(f"Session {session_id} shows anomalies")
        # Optionally proceed with caution or alert user
    
    # Proceed with operation
    execute_operation(data)
```

### 4. Session Termination

Clean up when session ends:

```python
def terminate_session(session_id):
    """Terminate KeyBridge session."""
    
    # Clean up session resources
    cleanup_session_resources(session_id)
    
    # Detach InterceptX monitoring
    interceptx_api.detach_session(session_id)
```

---

## API Reference

### Primary Functions

| Function | Purpose | When to Call |
|----------|---------|--------------|
| `attach_session(id, fp, params)` | Register session for monitoring | Once at session start |
| `observe_rtt(id, rtt_ms)` | Report round-trip time | After each message exchange |
| `evaluate(id)` | Get session verdict | Before critical operations or periodically |
| `verify_fingerprint(id, fp)` | Check fingerprint consistency | During rekeying or re-handshake |
| `detach_session(id)` | Unregister session | Once at session end |

### Utility Functions

| Function | Purpose |
|----------|---------|
| `is_session_attached(id)` | Check if session is monitored |
| `get_session_status(id)` | Get detailed diagnostics |
| `get_timing_statistics(id)` | Get RTT statistics |
| `get_active_sessions()` | List all monitored sessions |
| `get_session_count()` | Count active sessions |

---

## Example: Complete Integration

```python
from keybridge.interfaces import interceptx_api
import time
import hashlib

class KeyBridgeSession:
    """Enhanced KeyBridge session with InterceptX monitoring."""
    
    def __init__(self, session_id, peer_public_key):
        self.session_id = session_id
        self.peer_public_key = peer_public_key
        
        # Compute fingerprint
        self.fingerprint = hashlib.sha256(
            peer_public_key.encode()
        ).hexdigest()
        
        # Attach InterceptX
        interceptx_api.attach_session(
            session_id=self.session_id,
            fingerprint=self.fingerprint
        )
        
        print(f"Session {self.session_id} established with monitoring")
    
    def send_message(self, message):
        """Send message and monitor RTT."""
        start = time.time()
        
        # Simulate message exchange
        response = self._transport_send(message)
        
        # Measure and report RTT
        rtt_ms = (time.time() - start) * 1000
        interceptx_api.observe_rtt(self.session_id, rtt_ms)
        
        return response
    
    def perform_sensitive_operation(self, operation):
        """Execute operation with security check."""
        # Evaluate session health
        verdict = interceptx_api.evaluate(self.session_id)
        
        if verdict == "compromised":
            self.terminate()
            raise SecurityError("MITM detected - session terminated")
        
        if verdict == "suspicious":
            # Log warning but allow operation
            print(f"⚠️  Warning: Session {self.session_id} shows anomalies")
            status = interceptx_api.get_session_status(self.session_id)
            print(f"Details: {status['explanation']}")
        
        # Execute operation
        return operation()
    
    def rekey(self, new_peer_key):
        """Handle rekeying with fingerprint verification."""
        # Compute new fingerprint
        new_fp = hashlib.sha256(new_peer_key.encode()).hexdigest()
        
        # Verify it matches original
        if not interceptx_api.verify_fingerprint(self.session_id, new_fp):
            self.terminate()
            raise SecurityError("Fingerprint changed during rekey - MITM!")
        
        # Proceed with rekeying
        print("Fingerprint verified - rekeying safe")
    
    def terminate(self):
        """Clean session termination."""
        # Detach InterceptX
        interceptx_api.detach_session(self.session_id)
        
        # Clean up session resources
        print(f"Session {self.session_id} terminated")
    
    def _transport_send(self, message):
        """Simulate transport layer (placeholder)."""
        time.sleep(0.045)  # Simulate 45ms RTT
        return f"Response to: {message}"


# Usage example
if __name__ == "__main__":
    # Create session
    session = KeyBridgeSession("session-001", "peer-key-abc123")
    
    # Normal message exchange
    for i in range(5):
        response = session.send_message(f"Message {i}")
        print(f"Received: {response}")
    
    # Critical operation with security check
    def critical_task():
        return "Task completed successfully"
    
    result = session.perform_sensitive_operation(critical_task)
    print(result)
    
    # Terminate
    session.terminate()
```

---

## Monitoring Dashboard Example

```python
from keybridge.interfaces import interceptx_api

def display_monitoring_dashboard():
    """Display security monitoring dashboard."""
    
    sessions = interceptx_api.get_active_sessions()
    
    print("\n" + "="*70)
    print("  InterceptX Security Dashboard")
    print("="*70)
    print(f"\nTotal Active Sessions: {len(sessions)}\n")
    
    for session_id in sessions:
        status = interceptx_api.get_session_status(session_id)
        verdict = status['verdict'].upper()
        
        # Color code (for terminal with color support)
        icon = "✓" if verdict == "OK" else "⚠" if verdict == "SUSPICIOUS" else "✗"
        
        print(f"{icon} Session: {session_id}")
        print(f"  Verdict: {verdict}")
        print(f"  Anomaly Score: {status['anomaly_score']:.3f}")
        print(f"  Timing Samples: {status['timing_samples']}")
        print(f"  Fingerprint Mismatches: {status['fingerprint_mismatches']}")
        print(f"  Explanation: {status['explanation']}")
        print()
```

---

## Error Handling

```python
from keybridge.interfaces import interceptx_api

try:
    # Attach session
    interceptx_api.attach_session(session_id, fingerprint)
    
except ValueError as e:
    # Invalid input (empty session_id or fingerprint)
    log_error(f"Invalid session parameters: {e}")
    
except RuntimeError as e:
    # Session already attached or other runtime error
    log_warning(f"Session attachment failed: {e}")

try:
    # Observe RTT
    interceptx_api.observe_rtt(session_id, rtt_ms)
    
except ValueError as e:
    # Negative RTT
    log_error(f"Invalid RTT value: {e}")
    
except RuntimeError as e:
    # Session not registered
    log_error(f"Session not monitored: {e}")
```

---

## Performance Considerations

### Memory Usage
- ~2KB per session (50 RTT samples + metadata)
- 1000 sessions = ~2MB

### CPU Impact
- Negligible: simple arithmetic only
- <1ms per RTT observation
- <5ms per evaluation

### Best Practices
1. **Batch Evaluations**: Don't evaluate after every RTT; evaluate periodically or before critical ops
2. **Session Cleanup**: Always detach sessions when complete
3. **Window Size**: Default 50 samples is optimal; increase for more stable networks
4. **Thread Safety**: InterceptX is thread-safe for concurrent sessions

---

## Testing InterceptX

### Run the Demo

```bash
cd keybridge
python interceptx_demo.py
```

### Unit Test Example

```python
import unittest
from keybridge.interfaces import interceptx_api

class TestInterceptX(unittest.TestCase):
    
    def test_normal_session(self):
        """Test normal session receives OK verdict."""
        session_id = "test-normal"
        interceptx_api.attach_session(session_id, "fp123")
        
        # Add stable RTT samples
        for rtt in [45.0, 46.0, 44.5, 45.5, 46.2] * 4:
            interceptx_api.observe_rtt(session_id, rtt)
        
        verdict = interceptx_api.evaluate(session_id)
        self.assertEqual(verdict, "ok")
        
        interceptx_api.detach_session(session_id)
    
    def test_fingerprint_mismatch(self):
        """Test fingerprint mismatch triggers COMPROMISED."""
        session_id = "test-compromised"
        interceptx_api.attach_session(session_id, "fp-original")
        
        # Verify wrong fingerprint
        is_valid = interceptx_api.verify_fingerprint(session_id, "fp-attacker")
        self.assertFalse(is_valid)
        
        verdict = interceptx_api.evaluate(session_id)
        self.assertEqual(verdict, "compromised")
        
        interceptx_api.detach_session(session_id)

if __name__ == '__main__':
    unittest.main()
```

---

## Troubleshooting

### Issue: Session not found
**Cause**: Session not attached or already detached  
**Solution**: Call `is_session_attached()` before operations

### Issue: High false positive rate
**Cause**: Network instability or small window size  
**Solution**: Increase window size, adjust weights via `decision.set_weights()`

### Issue: Missed MITM attack
**Cause**: Attacker perfectly mimics timing or compromised initial handshake  
**Solution**: InterceptX is probabilistic; combine with other security measures

---

## Security Recommendations

1. **Defense in Depth**: InterceptX is ONE layer; use with:
   - Strong cryptography (proper key exchange)
   - Certificate pinning or TOFU
   - Secure initial handshake

2. **Action on Compromise**: When verdict is COMPROMISED:
   - Terminate session immediately
   - Alert user
   - Log incident for investigation

3. **Monitor Suspicious**: When verdict is SUSPICIOUS:
   - Continue monitoring
   - Log event
   - Consider user notification for sensitive operations

4. **Regular Evaluation**: Evaluate sessions:
   - Before sensitive operations (file transfers, key operations)
   - Periodically (every N messages or time interval)
   - After network changes

---

## Summary

InterceptX provides **passive, lightweight MITM detection** for KeyBridge sessions through:

✓ **Fingerprint Consistency**: Detects key substitution  
✓ **Timing Analysis**: Detects relay attacks  
✓ **Deterministic Logic**: No ML, no randomness  
✓ **Zero Dependencies**: Pure Python standard library  
✓ **Thread-Safe**: Handles concurrent sessions  
✓ **Read-Only**: No modification of KeyBridge internals  

**Integration is simple**: Attach → Observe → Evaluate → Detach

For complete documentation, see [keybridge/interceptx/README.md](../interceptx/README.md)
