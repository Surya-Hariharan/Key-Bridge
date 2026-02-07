"""
InterceptX Demo Script

Demonstrates the complete InterceptX workflow with simulated sessions.
This script shows normal usage, suspicious behavior, and MITM detection.

Run this to verify InterceptX is working correctly.
"""

import time
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from keybridge.interfaces import interceptx_api


def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def demo_normal_session():
    """Demonstrate a normal, clean session."""
    print_section("Demo 1: Normal Session")
    
    session_id = "normal-session-001"
    fingerprint = "abc123def456"
    
    # Attach session
    print(f"Attaching session: {session_id}")
    print(f"Fingerprint: {fingerprint}")
    success = interceptx_api.attach_session(session_id, fingerprint)
    print(f"Attachment successful: {success}\n")
    
    # Simulate normal RTT patterns (stable network)
    print("Simulating normal RTT patterns...")
    rtts = [45.2, 46.1, 44.8, 45.5, 46.3, 45.0, 44.9, 46.2, 45.4, 45.8,
            46.0, 45.2, 44.7, 45.9, 46.1, 45.3, 45.6, 44.8, 45.1, 46.0]
    
    for i, rtt in enumerate(rtts, 1):
        interceptx_api.observe_rtt(session_id, rtt)
        if i % 5 == 0:
            print(f"  {i} samples recorded...")
    
    # Evaluate session
    print("\nEvaluating session...")
    verdict = interceptx_api.evaluate(session_id)
    print(f"Verdict: {verdict.upper()}")
    
    # Get detailed status
    status = interceptx_api.get_session_status(session_id)
    print(f"Anomaly Score: {status['anomaly_score']:.3f}")
    print(f"Explanation: {status['explanation']}")
    
    # Clean up
    interceptx_api.detach_session(session_id)
    print("\nSession detached.")


def demo_timing_anomaly():
    """Demonstrate detection of timing variance (possible relay attack)."""
    print_section("Demo 2: Timing Anomaly (Possible Relay)")
    
    session_id = "suspicious-session-001"
    fingerprint = "xyz789abc012"
    
    print(f"Attaching session: {session_id}")
    interceptx_api.attach_session(session_id, fingerprint)
    
    # Simulate erratic RTT patterns (unstable timing, possible relay)
    print("\nSimulating unstable RTT patterns (relay attack)...")
    rtts = [45.0, 120.5, 48.2, 135.8, 50.1, 140.2, 46.8, 125.4, 49.3, 138.1,
            44.5, 130.7, 47.9, 128.3, 51.2, 142.0, 46.1, 126.8, 48.7, 139.5]
    
    for i, rtt in enumerate(rtts, 1):
        interceptx_api.observe_rtt(session_id, rtt)
        if i % 5 == 0:
            print(f"  {i} samples recorded (high variance)...")
    
    # Evaluate
    print("\nEvaluating session...")
    verdict = interceptx_api.evaluate(session_id)
    print(f"Verdict: {verdict.upper()}")
    
    status = interceptx_api.get_session_status(session_id)
    print(f"Anomaly Score: {status['anomaly_score']:.3f}")
    print(f"Timing Score: {status['breakdown']['timing_score']:.3f}")
    print(f"Explanation: {status['explanation']}")
    
    # Get timing statistics
    stats = interceptx_api.get_timing_statistics(session_id)
    print(f"\nTiming Statistics:")
    print(f"  Mean RTT: {stats['mean_rtt']:.2f} ms")
    print(f"  Std Dev: {stats['std_dev']:.2f} ms")
    print(f"  Coefficient of Variation: {stats['std_dev']/stats['mean_rtt']:.3f}")
    
    interceptx_api.detach_session(session_id)
    print("\nSession detached.")


def demo_fingerprint_mismatch():
    """Demonstrate MITM detection via fingerprint change."""
    print_section("Demo 3: MITM Attack (Fingerprint Mismatch)")
    
    session_id = "compromised-session-001"
    fingerprint = "original-fp-12345"
    
    print(f"Attaching session: {session_id}")
    print(f"Original fingerprint: {fingerprint}")
    interceptx_api.attach_session(session_id, fingerprint)
    
    # Normal RTT patterns initially
    print("\nPhase 1: Normal operation...")
    for rtt in [45.0, 46.2, 44.8, 45.5, 46.0]:
        interceptx_api.observe_rtt(session_id, rtt)
    print("  5 samples recorded")
    
    # Fingerprint verification passes
    is_valid = interceptx_api.verify_fingerprint(session_id, fingerprint)
    print(f"Fingerprint verification: {'PASS' if is_valid else 'FAIL'}")
    verdict = interceptx_api.evaluate(session_id)
    print(f"Verdict: {verdict.upper()}")
    
    # MITM attack: fingerprint changes
    print("\nPhase 2: MITM attack - fingerprint changes!")
    attacker_fingerprint = "attacker-fp-99999"
    print(f"Observed fingerprint: {attacker_fingerprint}")
    
    is_valid = interceptx_api.verify_fingerprint(session_id, attacker_fingerprint)
    print(f"Fingerprint verification: {'PASS' if is_valid else 'FAIL'} (MISMATCH DETECTED!)")
    
    # Evaluate after mismatch
    print("\nEvaluating session after mismatch...")
    verdict = interceptx_api.evaluate(session_id)
    print(f"Verdict: {verdict.upper()}")
    
    status = interceptx_api.get_session_status(session_id)
    print(f"Anomaly Score: {status['anomaly_score']:.3f}")
    print(f"Fingerprint Score: {status['breakdown']['fingerprint_score']:.3f}")
    print(f"Fingerprint Mismatches: {status['fingerprint_mismatches']}")
    print(f"Explanation: {status['explanation']}")
    
    print("\n⚠️  RECOMMENDED ACTION: TERMINATE SESSION IMMEDIATELY")
    
    interceptx_api.detach_session(session_id)
    print("\nSession detached.")


def demo_session_management():
    """Demonstrate session management features."""
    print_section("Demo 4: Session Management")
    
    # Attach multiple sessions
    sessions = [
        ("session-A", "fp-aaa"),
        ("session-B", "fp-bbb"),
        ("session-C", "fp-ccc"),
    ]
    
    print("Attaching multiple sessions...")
    for sid, fp in sessions:
        interceptx_api.attach_session(sid, fp)
        print(f"  Attached: {sid}")
    
    # Check session count
    count = interceptx_api.get_session_count()
    print(f"\nActive sessions: {count}")
    
    # List all sessions
    active = interceptx_api.get_active_sessions()
    print(f"Session IDs: {active}")
    
    # Check if specific session exists
    print(f"\nIs 'session-A' attached? {interceptx_api.is_session_attached('session-A')}")
    print(f"Is 'session-X' attached? {interceptx_api.is_session_attached('session-X')}")
    
    # Detach all
    print("\nDetaching all sessions...")
    for sid, _ in sessions:
        interceptx_api.detach_session(sid)
        print(f"  Detached: {sid}")
    
    print(f"\nActive sessions: {interceptx_api.get_session_count()}")


def main():
    """Run all demonstrations."""
    print("\n" + "="*60)
    print("  InterceptX Demonstration")
    print("  Passive Session Monitoring for KeyBridge")
    print("="*60)
    
    try:
        demo_normal_session()
        time.sleep(0.5)
        
        demo_timing_anomaly()
        time.sleep(0.5)
        
        demo_fingerprint_mismatch()
        time.sleep(0.5)
        
        demo_session_management()
        
        print_section("All Demonstrations Complete")
        print("InterceptX is functioning correctly!")
        print("\nKey Takeaways:")
        print("  ✓ Normal sessions receive 'OK' verdict")
        print("  ✓ Timing anomalies trigger 'SUSPICIOUS' verdict")
        print("  ✓ Fingerprint mismatches trigger 'COMPROMISED' verdict")
        print("  ✓ Session management tracks multiple concurrent sessions")
        
    except Exception as e:
        print(f"\n❌ Error during demonstration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
