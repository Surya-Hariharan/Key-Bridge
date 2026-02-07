# InterceptX

**Passive Session Monitoring for KeyBridge**

## What InterceptX Does

InterceptX is a lightweight, read-only security layer that monitors KeyBridge sessions for signs of Man-in-the-Middle (MITM) attacks. It operates **exclusively** at the session level by observing:

- Session fingerprints (identity hashes)
- Round-trip timing patterns
- Consistency of session metadata

When anomalies are detected, InterceptX assigns a verdict:
- **OK**: No significant anomalies
- **SUSPICIOUS**: Weak evidence of tampering
- **COMPROMISED**: Strong evidence of MITM or tampering

InterceptX does NOT prevent attacks; it detects them. Response actions (terminating sessions, alerting users) are the responsibility of KeyBridge.

---

## What InterceptX Does NOT Do

To maintain simplicity, security, and compatibility, InterceptX explicitly avoids:

1. **No Packet Inspection**: Does not examine packet contents, headers, or payloads
2. **No Cryptography**: Does not perform encryption, decryption, signing, or validation
3. **No Network Access**: Does not open sockets, capture traffic, or send packets
4. **No TLS Internals**: Does not assume or interact with TLS/SSL implementation details
5. **No Active Probing**: Purely passive; does not inject test traffic
6. **No Modification**: Read-only with respect to KeyBridge state and sessions

InterceptX is **not**:
- A network sniffer (e.g., Wireshark)
- An IDS/IPS (e.g., Snort)
- A TLS library or certificate validator
- A cryptographic framework

---

## Threat Model

### Assumptions

1. **Trusted Endpoints**: Both KeyBridge client and server are assumed to be trusted and uncompromised
2. **Hostile Network**: The network path may contain adversaries attempting MITM attacks
3. **Honest Timing**: Application-layer RTT measurements provided by KeyBridge are accurate
4. **Stable Identity**: Peer fingerprints (e.g., public key hashes) should remain constant per session

### Threats Detected

- **MITM Proxy**: Relay attacks introduce timing variance due to additional hops
- **Key Substitution**: Attacker replacing peer's public key changes the fingerprint
- **Session Hijacking**: Takeover mid-session causes fingerprint inconsistency

### Threats NOT Detected

- **Zero-delay MITM**: If attacker perfectly mimics timing, timing-based detection fails
- **Pre-Shared Attack**: If attacker compromises initial handshake, baseline fingerprint is wrong
- **Side-channel Attacks**: Timing-based cryptographic attacks are out of scope
- **Denial of Service**: InterceptX does not detect or prevent DoS

### Limitations

- **Probabilistic Detection**: No guarantee of perfect accuracy
- **False Positives**: Network congestion or legitimate routing changes may trigger alerts
- **False Negatives**: Sophisticated attackers may evade detection
- **Baseline Dependency**: Detection quality depends on initial session establishment being clean

**InterceptX does not claim perfect security.** It provides an additional detection layer, not absolute protection.

---

## Architecture

### Components

```
keybridge/
├── interceptx/               [Internal implementation]
│   ├── models.py             → Data structures (SessionState, TimingWindow, Verdict)
│   ├── binder.py             → Session registration and lifecycle
│   ├── timing.py             → RTT analysis and variance detection
│   ├── consistency.py        → Fingerprint verification
│   ├── decision.py           → Verdict computation (weighted scoring)
│   └── __init__.py           → Module exports
│
└── interfaces/
    └── interceptx_api.py     [Public API - USE THIS]
```

### Data Flow

```
KeyBridge Session
      |
      v
[1] attach_session(session_id, fingerprint)
      |
      v
[2] observe_rtt(session_id, rtt_ms)  <--- Called repeatedly
      |
      v
[3] evaluate(session_id)  --> Verdict: OK / SUSPICIOUS / COMPROMISED
```

### Detection Logic

**Timing Analysis**:
- Maintains sliding window of RTT samples (default: 50 samples)
- Computes coefficient of variation (CV = std_dev / mean)
- High CV indicates unstable timing, possible relay attack

**Fingerprint Consistency**:
- Stores baseline fingerprint at session start
- Checks all observed fingerprints against baseline
- **Any mismatch is critical**

**Verdict Computation**:
- Weighted scoring: Fingerprint (70%), Timing (30%)
- Deterministic thresholds (no ML or randomness)
- Single fingerprint mismatch → COMPROMISED
- High composite score → SUSPICIOUS

---

## Usage

### Basic Integration

```python
from keybridge.interfaces import interceptx_api

# 1. Attach monitoring when session starts
interceptx_api.attach_session(
    session_id="abc-123",
    fingerprint="a1b2c3d4e5f6..."  # Hash of peer's public key
)

# 2. Report RTT after each message exchange
start = time.time()
response = send_message(request)
rtt_ms = (time.time() - start) * 1000
interceptx_api.observe_rtt("abc-123", rtt_ms)

# 3. Evaluate session periodically or before critical operations
verdict = interceptx_api.evaluate("abc-123")
if verdict == "compromised":
    terminate_session("abc-123")
    alert_user("Potential MITM detected!")
```

### Advanced: Fingerprint Re-verification

```python
# During rekeying or periodic checks
current_fp = compute_peer_fingerprint()
if not interceptx_api.verify_fingerprint("abc-123", current_fp):
    log_alert("Fingerprint changed mid-session!")
```

### Session Cleanup

```python
# When session ends normally
interceptx_api.detach_session("abc-123")
```

---

## Configuration

InterceptX requires minimal configuration. Optional parameters:

```python
# Adjust RTT window size (default: 50 samples)
interceptx_api.attach_session(
    session_id="abc-123",
    fingerprint="...",
    params={"window_size": 100}
)
```

For advanced tuning (testing only):
```python
from keybridge.interceptx import decision

# Adjust detection weights (default: fingerprint=0.7, timing=0.3)
decision.set_weights(fingerprint_weight=0.8, timing_weight=0.2)
```

---

## ⚠️ KeyBridge Integration Reality

This section describes what KeyBridge **actually provides** based on analysis of the real codebase.

### Session Identifiers ✅

**Format**: UUID v4 strings  
**Example**: `"f47ac10b-58cc-4372-a567-0e02b2c3d479"`  
**Generation**: `str(uuid.uuid4())` in `session_service.py`  
**Status**: **Compatible** - InterceptX expects string session IDs

### Fingerprints ✅

**Format**: 6-character uppercase alphanumeric strings  
**Example**: `"ABC123"`, `"XYZ789"`  
**Algorithm**: `HMAC-SHA256(K, nonce_sender || nonce_receiver || session_id || "KeyBridge-v1")` truncated to base36  
**Purpose**: Human-readable out-of-band verification  
**Status**: **Compatible** - InterceptX validates 4-64 character strings

### RTT Measurement ❌

**Status**: **NOT IMPLEMENTED** in KeyBridge  
**Impact**: Timing-based MITM detection is **unavailable by default**

KeyBridge does NOT measure application-level round-trip times. The codebase contains no RTT tracking in:
- `session_service.py`
- `dh_key_exchange_service.py`
- `oob_session_service.py`
- Message exchange handlers

**What this means**:
- InterceptX timing analysis returns `score=0.0` (no evidence)
- Fingerprint detection still works normally
- Verdict can still detect MITM via fingerprint mismatch alone
- If you want timing detection, **YOU MUST add RTT measurement** to your code

**How to add RTT tracking** (optional):
```python
# In message exchange code:
import time
from keybridge.interfaces import interceptx_api

def send_message(session_id, request):
    start = time.time()
    response = your_transport_layer.send(request)
    rtt_ms = (time.time() - start) * 1000
    
    # Report to InterceptX
    interceptx_api.observe_rtt(session_id, rtt_ms)
    
    return response
```

### Migration Path

**Immediate usage** (fingerprint-only detection):
```python
# Works today with zero KeyBridge changes
from keybridge.interfaces import interceptx_api

# When session starts (in session_service.py)
session_id = str(uuid.uuid4())
fingerprint = compute_fingerprint(...)  # Returns 6-char string
interceptx_api.attach_session(session_id, fingerprint)

# When session completes
verdict = interceptx_api.evaluate(session_id)
if verdict == "compromised":
    # Abort session
    pass
```

**Future enhancement** (fingerprint + timing detection):
1. Add `time.time()` measurements around message exchanges
2. Call `interceptx_api.observe_rtt(session_id, rtt_ms)` after each exchange
3. No other changes needed - timing detection auto-enables when RTT data exists

**Do NOT**:
- Refactor KeyBridge to match InterceptX assumptions
- Add RTT measurement unless you specifically need timing-based detection
- Assume InterceptX requires both signals (fingerprint alone is sufficient)

---

## Why InterceptX is Lightweight

1. **No External Dependencies**: Pure Python 3.9+ standard library
2. **Minimal State**: Only stores session ID, fingerprint, and RTT samples
3. **Low Overhead**: Simple arithmetic (mean, variance) - no complex algorithms
4. **Passive Monitoring**: Zero active network operations
5. **Deterministic**: No randomness, no ML training required

Memory footprint per session: ~2KB (50 RTT samples + metadata)

---

## Diagnostics

Get detailed session status:

```python
status = interceptx_api.get_session_status("abc-123")
print(status)
```

Output:
```json
{
  "session_id": "abc-123",
  "verdict": "ok",
  "anomaly_score": 0.15,
  "breakdown": {
    "fingerprint_score": 0.0,
    "timing_score": 0.5,
    "composite_score": 0.15
  },
  "explanation": "Moderate timing variance",
  "fingerprint_mismatches": 0,
  "timing_samples": 42
}
```

Get timing statistics:
```python
stats = interceptx_api.get_timing_statistics("abc-123")
# {"sample_count": 42, "mean_rtt": 45.2, "variance": 12.3, "std_dev": 3.5}
```

---

## Testing

InterceptX behavior is deterministic and testable:

```python
# Simulate normal session
interceptx_api.attach_session("test-1", "fp123")
for rtt in [45, 46, 44, 45, 47]:
    interceptx_api.observe_rtt("test-1", rtt)
assert interceptx_api.evaluate("test-1") == "ok"

# Simulate MITM (fingerprint change)
interceptx_api.verify_fingerprint("test-1", "fp999")  # Different!
assert interceptx_api.evaluate("test-1") == "compromised"
```

For unit tests, see `keybridge/interceptx/tests/` (if implemented).

---

## Security Philosophy

InterceptX follows these principles:

1. **Defense in Depth**: Additional layer, not sole security mechanism
2. **Fail Open**: Detection failure does not break KeyBridge functionality
3. **Transparency**: Clear documentation of capabilities and limitations
4. **No False Confidence**: Honest about probabilistic nature of detection
5. **Minimal Privilege**: Read-only, no modification of system state

**Do not rely solely on InterceptX for security.** Use it as part of a comprehensive security strategy that includes:
- Strong cryptography (proper key exchange, encryption, signing)
- Certificate pinning or TOFU (Trust On First Use)
- User education and awareness
- Secure session establishment protocols

---

## Performance Characteristics

- **CPU**: Negligible (simple arithmetic only)
- **Memory**: ~2KB per session
- **Latency**: <1ms added latency per RTT observation
- **Scalability**: Handles thousands of concurrent sessions (limited by session count, not complexity)

---

## Future Considerations

Potential enhancements (not currently implemented):

- Persistent session state (for long-lived sessions across restarts)
- Configurable detection thresholds per deployment environment
- Integration with logging/monitoring systems (Prometheus, Grafana)
- Machine learning models for timing analysis (requires training data)

---

## License

See root `LICENSE` file for KeyBridge project licensing terms.

---

## Support

For questions or issues related to InterceptX:
1. Check this README for common questions
2. Review the public API documentation in `keybridge/interfaces/interceptx_api.py`
3. Contact the KeyBridge security team

---

**Version**: 1.0.0  
**Last Updated**: 2026-02-07  
**Maintained by**: KeyBridge Security Team
