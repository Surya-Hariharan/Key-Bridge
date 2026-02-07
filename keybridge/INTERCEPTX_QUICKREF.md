# InterceptX Quick Reference

## Installation
Already installed in: `keybridge/interceptx/`  
**No dependencies required** - uses Python standard library only

---

## Import

```python
from keybridge.interfaces import interceptx_api
```

**⚠️ IMPORTANT**: Only import from `keybridge.interfaces.interceptx_api`  
Never import directly from `keybridge.interceptx.*`

---

## Basic Usage (4 Steps)

### 1. Attach Session
```python
# When session starts
interceptx_api.attach_session(
    session_id="session-123",
    fingerprint="abc123def456..."  # Hash of peer's public key
)
```

### 2. Observe Timing
```python
# After each message round-trip
start = time.time()
response = send_message(request)
rtt_ms = (time.time() - start) * 1000
interceptx_api.observe_rtt("session-123", rtt_ms)
```

### 3. Evaluate
```python
# Before critical operations
verdict = interceptx_api.evaluate("session-123")

if verdict == "compromised":
    # MITM detected - terminate immediately
    terminate_session("session-123")
    alert_user("Security threat detected!")
    
elif verdict == "suspicious":
    # Timing anomaly - proceed with caution
    log_warning("Session shows anomalies")
    
else:  # verdict == "ok"
    # All clear
    pass
```

### 4. Detach Session
```python
# When session ends
interceptx_api.detach_session("session-123")
```

---

## API Quick Reference

| Function | Purpose | When to Call |
|----------|---------|--------------|
| `attach_session(id, fp, params)` | Start monitoring | Once at session start |
| `observe_rtt(id, rtt_ms)` | Report timing | After each message |
| `evaluate(id)` → verdict | Check health | Before critical ops |
| `verify_fingerprint(id, fp)` → bool | Check FP match | During rekeying |
| `detach_session(id)` | Stop monitoring | Once at session end |

### Verdict Values
- `"ok"` - Session is normal
- `"suspicious"` - Weak anomaly (timing variance)
- `"compromised"` - Strong anomaly (fingerprint mismatch)

---

## Advanced Usage

### Get Detailed Status
```python
status = interceptx_api.get_session_status("session-123")
# Returns: {
#   "verdict": "ok",
#   "anomaly_score": 0.15,
#   "breakdown": {...},
#   "explanation": "No anomalies detected",
#   "fingerprint_mismatches": 0,
#   "timing_samples": 42
# }
```

### Get Timing Stats
```python
stats = interceptx_api.get_timing_statistics("session-123")
# Returns: {
#   "sample_count": 42,
#   "mean_rtt": 45.2,
#   "variance": 12.3,
#   "std_dev": 3.5
# }
```

### Check Session Status
```python
if interceptx_api.is_session_attached("session-123"):
    # Session is being monitored
    pass
```

### List All Sessions
```python
active_sessions = interceptx_api.get_active_sessions()
# Returns: ["session-123", "session-456", ...]

count = interceptx_api.get_session_count()
# Returns: 2
```

---

## Configuration

### Custom Window Size
```python
# Default: 50 RTT samples
# Larger window = more stable, slower to detect anomalies
interceptx_api.attach_session(
    session_id="session-123",
    fingerprint="...",
    params={"window_size": 100}
)
```

---

## Error Handling

```python
try:
    interceptx_api.attach_session(session_id, fingerprint)
except ValueError:
    # Invalid input (empty session_id or fingerprint)
    log_error("Invalid session parameters")
except RuntimeError:
    # Session already attached
    log_warning("Session already monitored")

try:
    interceptx_api.observe_rtt(session_id, rtt_ms)
except ValueError:
    # Negative RTT
    log_error("Invalid RTT value")
except RuntimeError:
    # Session not registered
    log_error("Session not being monitored")
```

---

## Testing

### Run Demo
```bash
python keybridge/interceptx_demo.py
```

### Run Tests
```bash
python keybridge/test_interceptx.py
```

---

## Performance

- **Memory**: ~2KB per session (50 samples)
- **CPU**: <1ms per operation
- **Thread-safe**: Yes
- **Scalability**: 1000s of sessions

---

## Integration Pattern

```python
class KeyBridgeSession:
    def __init__(self, session_id, peer_key):
        self.session_id = session_id
        
        # Compute fingerprint
        fingerprint = hashlib.sha256(peer_key).hexdigest()
        
        # Attach monitoring
        interceptx_api.attach_session(session_id, fingerprint)
    
    def send_message(self, msg):
        start = time.time()
        response = self._transport_send(msg)
        rtt = (time.time() - start) * 1000
        
        interceptx_api.observe_rtt(self.session_id, rtt)
        return response
    
    def critical_operation(self, op):
        verdict = interceptx_api.evaluate(self.session_id)
        
        if verdict == "compromised":
            self.terminate()
            raise SecurityError("MITM detected")
        
        return op()
    
    def terminate(self):
        interceptx_api.detach_session(self.session_id)
```

---

## Best Practices

✅ **Always** attach session at the start  
✅ **Always** detach session at the end  
✅ **Always** evaluate before sensitive operations  
✅ **Never** ignore "compromised" verdict  
✅ **Log** "suspicious" verdicts for investigation  

❌ **Don't** evaluate after every RTT (too frequent)  
❌ **Don't** ignore errors from InterceptX  
❌ **Don't** import from `keybridge.interceptx.*` directly  
❌ **Don't** rely solely on InterceptX for security  

---

## Response Actions

| Verdict | Recommended Action |
|---------|-------------------|
| `ok` | Continue normally |
| `suspicious` | Log warning, monitor closely, optionally alert user |
| `compromised` | **Terminate session immediately**, alert user, log incident |

---

## Documentation

- **README**: `keybridge/interceptx/README.md`
- **Integration Guide**: `keybridge/INTERCEPTX_INTEGRATION.md`
- **Summary**: `keybridge/INTERCEPTX_SUMMARY.md`
- **This Card**: `keybridge/INTERCEPTX_QUICKREF.md`

---

## Support

For questions:
1. Check README.md
2. Check Integration Guide
3. Run demo script for examples
4. Review unit tests for usage patterns

---

**Version**: 1.0.0  
**Python**: 3.9+  
**Dependencies**: None  
**License**: See KeyBridge LICENSE
