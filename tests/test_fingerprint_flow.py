"""
Test Fingerprint Verification Flow
Tests the novelty MITM detection mechanism through fingerprint verification

Core Principle:
    FP = Truncate(HMAC-SHA256(K, Nonce_A || Nonce_B || Session_ID || Algorithm_ID))

Tests:
1. Fingerprint generation is deterministic (same inputs = same output)
2. Different shared secrets produce different fingerprints
3. Nonces are required for fingerprint computation
4. Fingerprint is 6 uppercase alphanumeric characters
5. MITM detection through fingerprint mismatch
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import base64
import secrets
from datetime import datetime, timezone

from app.services.fingerprint_verification_service import FingerprintVerificationService


def test_fingerprint_generation_deterministic():
    """Test that fingerprint generation is deterministic."""
    print("\n" + "="*60)
    print("TEST 1: Fingerprint Generation (Deterministic)")
    print("="*60)
    
    # Generate test data
    shared_secret = secrets.token_bytes(32)
    nonce_sender = secrets.token_bytes(16)
    nonce_receiver = secrets.token_bytes(16)
    session_id = "test-session-12345"
    
    print(f"\nShared Secret: {shared_secret.hex()[:32]}...")
    print(f"Nonce Sender: {nonce_sender.hex()[:16]}...")
    print(f"Nonce Receiver: {nonce_receiver.hex()[:16]}...")
    print(f"Session ID: {session_id}")
    
    # Generate fingerprint twice
    fp1 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    fp2 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    print(f"\nFingerprint 1: {fp1}")
    print(f"Fingerprint 2: {fp2}")
    
    assert fp1 == fp2, "Fingerprints should be identical for same inputs"
    print("✓ Fingerprints are identical (deterministic)")
    print("✓ TEST PASSED\n")


def test_fingerprint_format():
    """Test fingerprint format is 6 uppercase alphanumeric characters."""
    print("\n" + "="*60)
    print("TEST 2: Fingerprint Format Validation")
    print("="*60)
    
    shared_secret = secrets.token_bytes(32)
    nonce_sender = secrets.token_bytes(16)
    nonce_receiver = secrets.token_bytes(16)
    session_id = "format-test-session"
    
    fp = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    print(f"\nGenerated Fingerprint: {fp}")
    print(f"Length: {len(fp)} characters")
    
    # Verify length
    assert len(fp) == 6, f"Fingerprint length should be 6, got {len(fp)}"
    print("✓ Length is 6 characters")
    
    # Verify uppercase alphanumeric
    valid_chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for char in fp:
        assert char in valid_chars, f"Invalid character: {char}"
    print("✓ All characters are uppercase alphanumeric (0-9, A-Z)")
    
    print("✓ TEST PASSED\n")


def test_different_secrets_different_fingerprints():
    """Test that different shared secrets produce different fingerprints."""
    print("\n" + "="*60)
    print("TEST 3: Different Secrets = Different Fingerprints")
    print("="*60)
    
    # Same nonces and session ID, different secrets
    nonce_sender = secrets.token_bytes(16)
    nonce_receiver = secrets.token_bytes(16)
    session_id = "test-session-different"
    
    secret1 = secrets.token_bytes(32)
    secret2 = secrets.token_bytes(32)
    
    print(f"\nSecret 1: {secret1.hex()[:32]}...")
    print(f"Secret 2: {secret2.hex()[:32]}...")
    
    fp1 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=secret1,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    fp2 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=secret2,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    print(f"\nFingerprint 1: {fp1}")
    print(f"Fingerprint 2: {fp2}")
    
    assert fp1 != fp2, "Different secrets should produce different fingerprints"
    print("✓ Fingerprints are different (MITM would be detectable)")
    print("✓ TEST PASSED\n")


def test_mitm_detection_simulation():
    """
    Simulate MITM attack detection.
    
    Scenario:
    - Alice has secret K_Alice-MITM
    - Bob has secret K_MITM-Bob
    - These are different because MITM created separate DH exchanges
    - Alice and Bob compute fingerprints
    - Fingerprints don't match = MITM DETECTED!
    """
    print("\n" + "="*60)
    print("TEST 4: MITM Attack Detection Simulation")
    print("="*60)
    
    # Simulate MITM creating two different shared secrets
    k_alice_mitm = secrets.token_bytes(32)  # Secret between Alice and MITM
    k_mitm_bob = secrets.token_bytes(32)    # Secret between MITM and Bob
    
    # Same session parameters
    nonce_sender = secrets.token_bytes(16)
    nonce_receiver = secrets.token_bytes(16)
    session_id = "mitm-detection-test"
    
    print(f"\nScenario: MITM attack in progress")
    print(f"K_Alice-MITM: {k_alice_mitm.hex()[:32]}...")
    print(f"K_MITM-Bob: {k_mitm_bob.hex()[:32]}...")
    
    # Alice computes her fingerprint (using her secret with MITM)
    fp_alice = FingerprintVerificationService.compute_fingerprint(
        shared_secret=k_alice_mitm,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    # Bob computes his fingerprint (using his secret with MITM)
    fp_bob = FingerprintVerificationService.compute_fingerprint(
        shared_secret=k_mitm_bob,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id
    )
    
    print(f"\nAlice's Fingerprint: {fp_alice}")
    print(f"Bob's Fingerprint:   {fp_bob}")
    
    # The fingerprints should be DIFFERENT
    if fp_alice == fp_bob:
        print("✗ CRITICAL: Fingerprints match despite MITM!")
        print("✗ TEST FAILED\n")
        return False
    
    print("\n🚨 MITM DETECTED!")
    print("✓ Fingerprints don't match = MITM attack detected")
    print("✓ Session should be aborted")
    print("✓ TEST PASSED\n")
    return True


def test_nonce_uniqueness():
    """Test that nonces ensure fingerprint uniqueness per session."""
    print("\n" + "="*60)
    print("TEST 5: Nonce Uniqueness")
    print("="*60)
    
    # Same secret and session ID, different nonces
    shared_secret = secrets.token_bytes(32)
    session_id = "nonce-test-session"
    
    # Session 1 nonces
    nonce_sender_1 = FingerprintVerificationService.generate_nonce()
    nonce_receiver_1 = FingerprintVerificationService.generate_nonce()
    
    # Session 2 nonces (different)
    nonce_sender_2 = FingerprintVerificationService.generate_nonce()
    nonce_receiver_2 = FingerprintVerificationService.generate_nonce()
    
    print(f"\nSession 1 Nonces: {nonce_sender_1.hex()[:16]}..., {nonce_receiver_1.hex()[:16]}...")
    print(f"Session 2 Nonces: {nonce_sender_2.hex()[:16]}..., {nonce_receiver_2.hex()[:16]}...")
    
    fp1 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender_1,
        nonce_receiver=nonce_receiver_1,
        session_id=session_id
    )
    
    fp2 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender_2,
        nonce_receiver=nonce_receiver_2,
        session_id=session_id
    )
    
    print(f"\nFingerprint 1: {fp1}")
    print(f"Fingerprint 2: {fp2}")
    
    assert fp1 != fp2, "Different nonces should produce different fingerprints"
    print("✓ Nonces ensure fingerprint uniqueness (prevents replay attacks)")
    print("✓ TEST PASSED\n")


def test_session_id_binding():
    """Test that fingerprint is bound to session ID."""
    print("\n" + "="*60)
    print("TEST 6: Session ID Binding")
    print("="*60)
    
    shared_secret = secrets.token_bytes(32)
    nonce_sender = secrets.token_bytes(16)
    nonce_receiver = secrets.token_bytes(16)
    
    session_id_1 = "session-alpha"
    session_id_2 = "session-beta"
    
    print(f"\nSession ID 1: {session_id_1}")
    print(f"Session ID 2: {session_id_2}")
    
    fp1 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id_1
    )
    
    fp2 = FingerprintVerificationService.compute_fingerprint(
        shared_secret=shared_secret,
        nonce_sender=nonce_sender,
        nonce_receiver=nonce_receiver,
        session_id=session_id_2
    )
    
    print(f"\nFingerprint for {session_id_1}: {fp1}")
    print(f"Fingerprint for {session_id_2}: {fp2}")
    
    assert fp1 != fp2, "Different session IDs should produce different fingerprints"
    print("✓ Fingerprints are bound to session ID (prevents cross-session attacks)")
    print("✓ TEST PASSED\n")


def main():
    """Run all fingerprint verification tests."""
    print("\n" + "="*60)
    print("FINGERPRINT VERIFICATION TEST SUITE")
    print("="*60)
    print("Testing novelty MITM detection mechanism")
    print("Formula: FP = Truncate(HMAC-SHA256(K, Nonces || Session_ID || Algorithm_ID))")
    print("")
    
    tests = [
        ("Deterministic Generation", test_fingerprint_generation_deterministic),
        ("Format Validation", test_fingerprint_format),
        ("Different Secrets", test_different_secrets_different_fingerprints),
        ("MITM Detection", test_mitm_detection_simulation),
        ("Nonce Uniqueness", test_nonce_uniqueness),
        ("Session ID Binding", test_session_id_binding),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result is None or result:
                passed += 1
            else:
                failed += 1
                print(f"✗ {test_name} FAILED")
        except Exception as e:
            failed += 1
            print(f"✗ {test_name} FAILED with exception:")
            print(f"  {str(e)}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Total Tests: {len(tests)}")
    print(f"Passed: {passed} ✓")
    print(f"Failed: {failed} ✗")
    
    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! Fingerprint verification is working correctly.")
        print("\nKey Properties Verified:")
        print("  ✓ Deterministic: Same inputs produce same fingerprint")
        print("  ✓ 6-character uppercase alphanumeric format")
        print("  ✓ MITM Detectable: Different secrets = different fingerprints")
        print("  ✓ Nonce protection against replay attacks")
        print("  ✓ Session binding prevents cross-session attacks")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please review errors above.")
    
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
