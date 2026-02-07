# InterceptX Architecture Diagram

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         KeyBridge Application                       │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │              KeyBridge Session Management                      │ │
│  │                                                                │ │
│  │   • Establish sessions                                         │ │
│  │   • Exchange messages                                          │ │
│  │   • Measure RTT                                                │ │
│  │   • Compute fingerprints                                       │ │
│  └────────────────────────┬──────────────────────────────────────┘ │
│                           │                                         │
│                           │ Uses public API only                    │
│                           ▼                                         │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │        keybridge.interfaces.interceptx_api                     │ │
│  │        ═══════════════════════════════════                     │ │
│  │                                                                │ │
│  │  attach_session(id, fingerprint)                               │ │
│  │  observe_rtt(id, rtt_ms)                                       │ │
│  │  evaluate(id) → verdict                                        │ │
│  │  verify_fingerprint(id, fp)                                    │ │
│  │  detach_session(id)                                            │ │
│  │                                                                │ │
│  └────────────────────────┬──────────────────────────────────────┘ │
│                           │                                         │
└───────────────────────────┼─────────────────────────────────────────┘
                            │
                            │ Delegates internally
                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    keybridge.interceptx                             │
│                    ═══════════════════                              │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  models.py   │  │  binder.py   │  │  timing.py   │             │
│  │              │  │              │  │              │             │
│  │ • Verdict    │  │ • Registry   │  │ • RTT        │             │
│  │ • SessionState│  │ • Thread     │  │   analysis   │             │
│  │ • TimingWindow│  │   safety     │  │ • Variance   │             │
│  │              │  │ • Lifecycle  │  │   detection  │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐                                │
│  │consistency.py│  │ decision.py  │                                │
│  │              │  │              │                                │
│  │ • Fingerprint│  │ • Weighted   │                                │
│  │   verification│  │   scoring    │                                │
│  │ • Mismatch   │  │ • Verdict    │                                │
│  │   tracking   │  │   logic      │                                │
│  └──────────────┘  └──────────────┘                                │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘


                            ▼
                    No Network I/O
                    No Crypto Ops
                    No Packet Access
                    Read-Only Observer
```

---

## Data Flow Diagram

```
┌───────────────────────────────────────────────────────────────────────┐
│ 1. SESSION ESTABLISHMENT                                              │
└───────────────────────────────────────────────────────────────────────┘

KeyBridge Session Start
    │
    ├─► Compute peer_fingerprint = hash(peer_public_key)
    │
    └─► interceptx_api.attach_session(session_id, peer_fingerprint)
            │
            └─► binder.register_session()
                    │
                    └─► Create SessionState
                            │
                            ├─► Store session_id
                            ├─► Store fingerprint (baseline)
                            ├─► Initialize TimingWindow
                            └─► Set verdict = OK


┌───────────────────────────────────────────────────────────────────────┐
│ 2. MESSAGE EXCHANGE (repeated)                                        │
└───────────────────────────────────────────────────────────────────────┘

KeyBridge sends message
    │
    ├─► start_time = now()
    ├─► response = send_and_receive()
    ├─► rtt_ms = (now() - start_time) * 1000
    │
    └─► interceptx_api.observe_rtt(session_id, rtt_ms)
            │
            └─► timing.update_rtt()
                    │
                    └─► SessionState.timing_window.add_sample(rtt_ms)
                            │
                            └─► Sliding window updated


┌───────────────────────────────────────────────────────────────────────┐
│ 3. SECURITY EVALUATION                                                │
└───────────────────────────────────────────────────────────────────────┘

KeyBridge before critical operation
    │
    └─► verdict = interceptx_api.evaluate(session_id)
            │
            └─► decision.evaluate_session()
                    │
                    ├─► fingerprint_score = consistency.compute_fingerprint_score()
                    │       │
                    │       └─► Check mismatch count
                    │               │
                    │               └─► 0 mismatches → score = 0.0
                    │                   >0 mismatches → score = 1.0
                    │
                    ├─► timing_score = timing.get_timing_score()
                    │       │
                    │       └─► Compute coefficient of variation (CV)
                    │               │
                    │               ├─► CV < 0.2 → score = 0.0
                    │               ├─► CV 0.2-0.5 → score = (CV - 0.2) / 0.3
                    │               └─► CV > 0.5 → score = 1.0
                    │
                    ├─► composite_score = 0.7 * fingerprint_score
                    │                   + 0.3 * timing_score
                    │
                    └─► Determine verdict:
                            │
                            ├─► fingerprint_score > 0 → COMPROMISED
                            ├─► composite_score ≥ 0.5 → SUSPICIOUS
                            └─► else → OK


┌───────────────────────────────────────────────────────────────────────┐
│ 4. FINGERPRINT VERIFICATION (optional, during rekeying)               │
└───────────────────────────────────────────────────────────────────────┘

KeyBridge rekeying
    │
    ├─► new_fingerprint = hash(new_peer_key)
    │
    └─► is_valid = interceptx_api.verify_fingerprint(session_id, new_fingerprint)
            │
            └─► consistency.check_fingerprint()
                    │
                    ├─► Compare new_fingerprint with baseline
                    │
                    ├─► Match → return True
                    │
                    └─► Mismatch → increment mismatch_count
                                 → return False
                                 → Next evaluate() will return COMPROMISED


┌───────────────────────────────────────────────────────────────────────┐
│ 5. SESSION TERMINATION                                                │
└───────────────────────────────────────────────────────────────────────┘

KeyBridge session ends
    │
    └─► interceptx_api.detach_session(session_id)
            │
            └─► binder.remove_session()
                    │
                    └─► Delete SessionState from registry
                            │
                            └─► Free memory
```

---

## Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     SessionRegistry                             │
│                     ══════════════                              │
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐      │
│  │  sessions: Dict[session_id, SessionState]            │      │
│  │  lock: threading.Lock                                │      │
│  └──────────────────────────────────────────────────────┘      │
│                                                                 │
│  Thread-safe access to all monitored sessions                  │
└────────┬──────────────────────────────────────────┬────────────┘
         │                                          │
         │ get/update                               │ get/update
         ▼                                          ▼
┌──────────────────┐                       ┌──────────────────┐
│ timing.py        │                       │ consistency.py   │
│                  │                       │                  │
│ • update_rtt()   │                       │ • check_fp()     │
│ • get_score()    │                       │ • get_mismatches()│
└────────┬─────────┘                       └────────┬─────────┘
         │                                          │
         │ read SessionState                        │ read SessionState
         ▼                                          ▼
         └──────────────┐       ┌──────────────────┘
                        │       │
                        ▼       ▼
                  ┌─────────────────┐
                  │  decision.py    │
                  │                 │
                  │ • evaluate()    │
                  │ • combines      │
                  │   all signals   │
                  └─────────────────┘
                          │
                          │ returns
                          ▼
                    ┌─────────┐
                    │ Verdict │
                    └─────────┘
```

---

## Security Boundaries

```
┌─────────────────────────────────────────────────────────────┐
│                    TRUSTED ZONE                             │
│                                                             │
│  ┌────────────────────────────────────────────────────┐    │
│  │         KeyBridge Application                      │    │
│  │                                                     │    │
│  │  • Cryptographic operations                        │    │
│  │  • Key management                                  │    │
│  │  • Message encryption/decryption                   │    │
│  │  • Session establishment                           │    │
│  └──────────────────┬─────────────────────────────────┘    │
│                     │                                       │
│                     │ Provides metadata only:               │
│                     │ • session_id                          │
│                     │ • fingerprint (hash only)             │
│                     │ • rtt_ms (timing)                     │
│                     │                                       │
│                     ▼                                       │
│  ┌────────────────────────────────────────────────────┐    │
│  │         InterceptX (Read-Only Observer)            │    │
│  │                                                     │    │
│  │  • Stores session_id, fingerprint, RTT samples     │    │
│  │  • Computes statistics (mean, variance)            │    │
│  │  • Detects anomalies (fingerprint, timing)         │    │
│  │  • Returns verdict (ok/suspicious/compromised)     │    │
│  │                                                     │    │
│  │  NO ACCESS TO:                                     │    │
│  │  ✗ Cryptographic keys                              │    │
│  │  ✗ Plaintext messages                              │    │
│  │  ✗ Encrypted payloads                              │    │
│  │  ✗ Network packets                                 │    │
│  │  ✗ TLS internals                                   │    │
│  └────────────────────────────────────────────────────┘    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                             │
                             │ Observes only
                             ▼
                  ┌──────────────────┐
                  │  HOSTILE NETWORK │
                  │                  │
                  │  • MITM proxies  │
                  │  • Eavesdroppers │
                  │  • Attackers     │
                  └──────────────────┘
```

---

## Detection Logic Flow

```
                    ┌──────────────────────┐
                    │  evaluate_session()  │
                    └──────────┬───────────┘
                               │
                ┌──────────────┴──────────────┐
                │                             │
                ▼                             ▼
    ┌───────────────────────┐    ┌───────────────────────┐
    │ Fingerprint Analysis  │    │   Timing Analysis     │
    └───────┬───────────────┘    └───────┬───────────────┘
            │                            │
            ▼                            ▼
    ┌───────────────┐          ┌────────────────────┐
    │ Mismatches?   │          │ Coefficient of     │
    │               │          │ Variation (CV)     │
    └───┬───────────┘          └────────┬───────────┘
        │                               │
        ├─ 0 mismatches → score = 0.0   ├─ CV < 0.2 → score = 0.0
        │                               │
        └─ >0 mismatches → score = 1.0  ├─ CV 0.2-0.5 → score = 0.0-1.0
                │                       │
                │                       └─ CV > 0.5 → score = 1.0
                │                               │
                ▼                               ▼
         fp_score = 0.0 or 1.0         timing_score = 0.0-1.0
                │                               │
                └───────────┬───────────────────┘
                            │
                            ▼
                ┌───────────────────────┐
                │  Weighted Composite   │
                │                       │
                │  0.7 × fp_score +     │
                │  0.3 × timing_score   │
                └───────────┬───────────┘
                            │
                            ▼
                ┌───────────────────────┐
                │   Decision Thresholds │
                │                       │
                │ fp_score > 0?         │
                │   → COMPROMISED       │
                │                       │
                │ composite ≥ 0.5?      │
                │   → SUSPICIOUS        │
                │                       │
                │ else?                 │
                │   → OK                │
                └───────────┬───────────┘
                            │
                            ▼
                      ┌──────────┐
                      │ VERDICT  │
                      └──────────┘
```

---

## Thread Safety Model

```
┌─────────────────────────────────────────────────────────┐
│              Multiple KeyBridge Threads                 │
│                                                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐   │
│  │ Thread 1│  │ Thread 2│  │ Thread 3│  │ Thread N│   │
│  │         │  │         │  │         │  │         │   │
│  │Session A│  │Session B│  │Session C│  │Session N│   │
│  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘   │
│       │            │            │            │         │
└───────┼────────────┼────────────┼────────────┼─────────┘
        │            │            │            │
        │ concurrent │ concurrent │ concurrent │
        │   access   │   access   │   access   │
        ▼            ▼            ▼            ▼
┌─────────────────────────────────────────────────────────┐
│            SessionRegistry (Thread-Safe)                │
│            ═══════════════════════════                  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │          with self._lock:                        │  │
│  │              • register_session()                │  │
│  │              • get_session()                     │  │
│  │              • remove_session()                  │  │
│  │              • get_all_session_ids()             │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Sessions Dict                                   │  │
│  │  {                                               │  │
│  │    "session-A": SessionState(...),               │  │
│  │    "session-B": SessionState(...),               │  │
│  │    "session-C": SessionState(...),               │  │
│  │    ...                                           │  │
│  │  }                                               │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘

Locking Strategy:
• Global lock protects session registry
• No lock contention for different sessions
• Short critical sections (fast operations only)
• No I/O inside critical sections
```

---

## Version Information

**Version**: 1.0.0  
**Python**: 3.9+  
**Dependencies**: None (Python stdlib only)  
**Thread Safety**: Full  
**Status**: Production Ready
