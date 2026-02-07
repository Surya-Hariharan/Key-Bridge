"""
InterceptX Integration Example for KeyBridge

This demonstrates how to integrate InterceptX with KeyBridge's actual
session management and fingerprint verification services.

CRITICAL: This is an EXAMPLE. Actual integration requires modifying
app/services/session_service.py and app/services/fingerprint_verification_service.py
"""

import uuid
from typing import Optional
from keybridge.interfaces import interceptx_api


# ============================================================================
#  EXAMPLE: Session Service Integration
# ============================================================================

class SessionServiceIntegration:
    """
    Shows how to integrate InterceptX into app/services/session_service.py
    """
    
    def create_session_with_monitoring(
        self,
        sender_id: str,
        receiver_id: str,
        fingerprint: str  # From fingerprint_verification_service
    ) -> dict:
        """
        Creates a session and attaches InterceptX monitoring.
        
        This mirrors the real SessionService.create_session() method.
        """
        # 1. Generate session ID (KeyBridge uses UUID v4)
        session_id = str(uuid.uuid4())
        
        # 2. Attach InterceptX monitoring IMMEDIATELY
        # Fingerprint is computed by fingerprint_verification_service
        interceptx_api.attach_session(
            session_id=session_id,
            fingerprint=fingerprint  # 6-char string like "ABC123"
        )
        
        # 3. Create session in database (existing KeyBridge logic)
        session_data = {
            "session_id": session_id,
            "sender_id": sender_id,
            "receiver_id": receiver_id,
            "status": "PENDING",
            "approach": "fingerprint"
        }
        # db.insert_session(session_data)  # Existing KeyBridge code
        
        print(f"✅ Session {session_id} created and attached to InterceptX")
        return session_data
    
    def complete_session_with_verification(self, session_id: str) -> bool:
        """
        Completes a session after checking InterceptX verdict.
        
        This should be called before allowing file transfer completion.
        """
        # 1. Get InterceptX verdict
        verdict = interceptx_api.evaluate(session_id)
        
        # 2. Decide based on verdict
        if verdict == "compromised":
            print(f"❌ Session {session_id} COMPROMISED - aborting")
            # Terminate session, alert user
            return False
        
        elif verdict == "suspicious":
            print(f"⚠️  Session {session_id} SUSPICIOUS - requiring re-verification")
            # Could require out-of-band fingerprint re-check
            # For now, allow but log warning
            pass
        
        else:  # verdict == "ok"
            print(f"✅ Session {session_id} OK")
        
        # 3. Complete session (existing KeyBridge logic)
        # db.update_session_status(session_id, "COMPLETED")
        
        # 4. Detach from InterceptX
        interceptx_api.detach_session(session_id)
        
        return True


# ============================================================================
#  EXAMPLE: Fingerprint Verification Integration
# ============================================================================

class FingerprintVerificationIntegration:
    """
    Shows how to integrate InterceptX into fingerprint_verification_service.py
    """
    
    def verify_fingerprint_with_monitoring(
        self,
        session_id: str,
        provided_fingerprint: str
    ) -> bool:
        """
        Verifies fingerprint and reports to InterceptX.
        
        This mirrors the real FingerprintVerificationService.verify() method.
        """
        # 1. Let InterceptX check fingerprint consistency
        is_consistent = interceptx_api.verify_fingerprint(
            session_id=session_id,
            observed_fingerprint=provided_fingerprint
        )
        
        if not is_consistent:
            print(f"❌ Fingerprint mismatch detected by InterceptX!")
            print(f"   Session {session_id} may be compromised")
            return False
        
        # 2. Perform cryptographic verification (existing KeyBridge logic)
        # expected_fp = compute_fingerprint_from_shared_secret(...)
        # crypto_match = hmac.compare_digest(expected_fp, provided_fingerprint)
        
        print(f"✅ Fingerprint {provided_fingerprint} verified")
        return True


# ============================================================================
#  EXAMPLE: Optional RTT Tracking (if you add timing measurement)
# ============================================================================

class MessageExchangeWithRTT:
    """
    OPTIONAL: Shows how to add RTT tracking if you want timing-based detection.
    
    NOTE: KeyBridge does NOT currently measure RTT. This is only needed if
    you want to enable timing-based MITM detection.
    """
    
    def send_message_with_timing(
        self,
        session_id: str,
        message: dict
    ) -> dict:
        """
        Sends a message and reports RTT to InterceptX.
        """
        import time
        
        # 1. Record start time
        start = time.time()
        
        # 2. Send message (your existing transport code)
        # response = your_transport.send(message)
        response = {"status": "ok"}  # Simulated
        
        # 3. Calculate RTT in milliseconds
        rtt_ms = (time.time() - start) * 1000
        
        # 4. Report to InterceptX
        interceptx_api.observe_rtt(session_id, rtt_ms)
        
        print(f"📊 RTT for session {session_id}: {rtt_ms:.2f}ms")
        return response


# ============================================================================
#  DEMONSTRATION
# ============================================================================

def demonstrate_integration():
    """
    Shows a complete example of InterceptX integration.
    """
    print("\n" + "="*70)
    print("InterceptX KeyBridge Integration Example")
    print("="*70 + "\n")
    
    # Initialize services
    session_service = SessionServiceIntegration()
    fingerprint_service = FingerprintVerificationIntegration()
    
    # Scenario: Normal session lifecycle
    print("Scenario 1: Normal Session\n" + "-"*40)
    
    # 1. Create session (sender initiates)
    session = session_service.create_session_with_monitoring(
        sender_id="user-alice",
        receiver_id="user-bob",
        fingerprint="ABC123"  # From fingerprint_verification_service
    )
    session_id = session["session_id"]
    
    # 2. Receiver verifies fingerprint out-of-band
    print()
    fingerprint_service.verify_fingerprint_with_monitoring(
        session_id=session_id,
        provided_fingerprint="ABC123"  # Same as baseline
    )
    
    # 3. Complete session
    print()
    session_service.complete_session_with_verification(session_id)
    
    print("\n" + "="*70)
    print("\nScenario 2: MITM Attack (fingerprint changes)\n" + "-"*40)
    
    # 1. Create session
    session2 = session_service.create_session_with_monitoring(
        sender_id="user-carol",
        receiver_id="user-dave",
        fingerprint="XYZ789"  # Original fingerprint
    )
    session_id2 = session2["session_id"]
    
    # 2. Attacker changes fingerprint mid-session
    print()
    print("🔴 Attacker intercepts and changes fingerprint!")
    fingerprint_service.verify_fingerprint_with_monitoring(
        session_id=session_id2,
        provided_fingerprint="ATTACK"  # Different!
    )
    
    # 3. Try to complete (should fail)
    print()
    session_service.complete_session_with_verification(session_id2)
    
    print("\n" + "="*70)
    print("Integration example complete.")
    print("="*70 + "\n")


if __name__ == "__main__":
    demonstrate_integration()
