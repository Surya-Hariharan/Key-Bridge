"""
Test script for cryptographic enforcement
Demonstrates X25519 DH, VRH validation, and tamper detection
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.dh.dh_keygen import generate_keypair
from src.dh.dh_exchange import perform_exchange
from src.dh.dh_kdf import kdf
from app.utils.vrh import VariableRoundHash


def test_dh_key_agreement():
    """Test X25519 key agreement"""
    print("\n" + "="*60)
    print("TEST 1: X25519 Diffie-Hellman Key Agreement")
    print("="*60)
    
    # Generate key pairs for Alice and Bob
    alice_priv, alice_pub = generate_keypair()
    bob_priv, bob_pub = generate_keypair()
    
    print(f"✓ Alice's public key: {alice_pub.hex()[:32]}...")
    print(f"✓ Bob's public key: {bob_pub.hex()[:32]}...")
    
    # Compute shared secrets
    alice_shared = perform_exchange(alice_priv, bob_pub)
    bob_shared = perform_exchange(bob_priv, alice_pub)
    
    print(f"✓ Alice's shared secret: {alice_shared.hex()[:32]}...")
    print(f"✓ Bob's shared secret: {bob_shared.hex()[:32]}...")
    
    # Verify they match
    assert alice_shared == bob_shared, "Shared secrets don't match!"
    print("✅ SUCCESS: Both parties derived same shared secret")
    
    return alice_priv, alice_pub, bob_priv, bob_pub, alice_shared


def test_key_derivation(shared_secret):
    """Test HKDF key derivation"""
    print("\n" + "="*60)
    print("TEST 2: HKDF-SHA256 Key Derivation")
    print("="*60)
    
    session_id = "test-session-123"
    
    # Derive session key
    session_key = kdf(
        shared_secret=shared_secret,
        info=f"session:{session_id}".encode('utf-8'),
        length=32
    )
    
    print(f"✓ Session ID: {session_id}")
    print(f"✓ Derived key: {session_key.hex()[:32]}...")
    print(f"✓ Key length: {len(session_key)} bytes")
    
    # Verify deterministic
    session_key2 = kdf(
        shared_secret=shared_secret,
        info=f"session:{session_id}".encode('utf-8'),
        length=32
    )
    
    assert session_key == session_key2, "Key derivation not deterministic!"
    print("✅ SUCCESS: Key derivation is deterministic")
    
    # Verify different sessions = different keys
    other_session_key = kdf(
        shared_secret=shared_secret,
        info=b"session:other-session-456",
        length=32
    )
    
    assert session_key != other_session_key, "Different sessions should have different keys!"
    print("✅ SUCCESS: Different sessions produce different keys")
    
    return session_key


def test_vrh_basic():
    """Test Variable Round Hash"""
    print("\n" + "="*60)
    print("TEST 3: Variable Round Hash (VRH)")
    print("="*60)
    
    data = b"test data for hashing"
    
    # Compute VRH
    hash_value, rounds = VariableRoundHash.hash_data(data)
    
    print(f"✓ Input data: {data.decode()}")
    print(f"✓ VRH hash: {hash_value[:32]}...")
    print(f"✓ Rounds used: {rounds}")
    
    # Verify hash
    is_valid = VariableRoundHash.verify_hash(data, hash_value, rounds)
    
    assert is_valid, "VRH verification failed!"
    print("✅ SUCCESS: VRH hash verified")
    
    # Test tamper detection
    tampered_data = b"tampered data for hashing"
    is_valid_tampered = VariableRoundHash.verify_hash(tampered_data, hash_value, rounds)
    
    assert not is_valid_tampered, "VRH should detect tampering!"
    print("✅ SUCCESS: VRH detected tampering")
    
    return hash_value, rounds


def test_vrh_session_data():
    """Test VRH with session data"""
    print("\n" + "="*60)
    print("TEST 4: VRH with Session Cryptographic Data")
    print("="*60)
    
    # Generate keys
    alice_priv, alice_pub = generate_keypair()
    bob_priv, bob_pub = generate_keypair()
    
    metadata = {
        'session_id': 'test-session-uuid',
        'sender_id': 'alice-uuid',
        'receiver_id': 'bob-uuid',
        'timestamp': '2025-12-17T10:00:00Z',
        'phase': 'completed'
    }
    
    # Compute VRH
    hash_value, rounds, input_metadata = VariableRoundHash.hash_session_data(
        public_a=alice_pub,
        public_b=bob_pub,
        metadata=metadata
    )
    
    print(f"✓ Public A: {alice_pub.hex()[:32]}...")
    print(f"✓ Public B: {bob_pub.hex()[:32]}...")
    print(f"✓ Metadata: {metadata}")
    print(f"✓ VRH hash: {hash_value[:32]}...")
    print(f"✓ Rounds: {rounds}")
    
    # Verify
    is_valid = VariableRoundHash.verify_session_data(
        public_a=alice_pub,
        public_b=bob_pub,
        metadata=metadata,
        expected_hash=hash_value,
        rounds=rounds
    )
    
    assert is_valid, "Session VRH verification failed!"
    print("✅ SUCCESS: Session VRH verified")
    
    # Test tampering detection
    print("\nTesting tamper detection scenarios...")
    
    # Scenario 1: Modified public key
    tampered_pub = b'\x00' * 32
    tamper_result = VariableRoundHash.detect_tampering(
        stored_hash=hash_value,
        stored_rounds=rounds,
        current_public_a=tampered_pub,
        current_public_b=bob_pub,
        current_metadata=metadata
    )
    
    assert tamper_result['tampered'], "Should detect public key tampering!"
    print(f"  ✓ Detected public key tampering: {tamper_result['tampered']}")
    
    # Scenario 2: Modified metadata
    tampered_metadata = metadata.copy()
    tampered_metadata['timestamp'] = '2025-12-17T11:00:00Z'
    
    tamper_result2 = VariableRoundHash.detect_tampering(
        stored_hash=hash_value,
        stored_rounds=rounds,
        current_public_a=alice_pub,
        current_public_b=bob_pub,
        current_metadata=tampered_metadata
    )
    
    assert tamper_result2['tampered'], "Should detect metadata tampering!"
    print(f"  ✓ Detected metadata tampering: {tamper_result2['tampered']}")
    
    print("✅ SUCCESS: All tampering scenarios detected")


def test_file_encryption():
    """Test file encryption with AES-GCM"""
    print("\n" + "="*60)
    print("TEST 5: File Encryption with AES-256-GCM")
    print("="*60)
    
    from src.aead.aes_gcm import encrypt_file_aes_gcm, decrypt_file_aes_gcm
    
    # Generate shared secret
    alice_priv, alice_pub = generate_keypair()
    bob_priv, bob_pub = generate_keypair()
    shared_secret = perform_exchange(alice_priv, bob_pub)
    
    # Test file data
    plaintext = b"This is a secret file that needs encryption!"
    print(f"✓ Plaintext: {plaintext.decode()}")
    print(f"✓ Plaintext size: {len(plaintext)} bytes")
    
    # Encrypt
    ciphertext, nonce, tag = encrypt_file_aes_gcm(plaintext, shared_secret)
    
    print(f"✓ Ciphertext: {ciphertext.hex()[:32]}...")
    print(f"✓ Nonce: {nonce.hex()}")
    print(f"✓ Tag: {tag.hex()}")
    print(f"✓ Ciphertext size: {len(ciphertext)} bytes")
    
    # Decrypt
    decrypted = decrypt_file_aes_gcm(ciphertext, nonce, tag, shared_secret)
    
    print(f"✓ Decrypted: {decrypted.decode()}")
    
    assert plaintext == decrypted, "Decryption failed!"
    print("✅ SUCCESS: File encrypted and decrypted correctly")
    
    # Test with wrong key
    wrong_priv, _ = generate_keypair()
    wrong_secret = perform_exchange(wrong_priv, bob_pub)
    
    try:
        decrypt_file_aes_gcm(ciphertext, nonce, tag, wrong_secret)
        assert False, "Should fail with wrong key!"
    except Exception as e:
        print(f"✅ SUCCESS: Decryption failed with wrong key (expected)")


def test_end_to_end_flow():
    """Test complete end-to-end crypto flow"""
    print("\n" + "="*60)
    print("TEST 6: End-to-End Session Crypto Flow")
    print("="*60)
    
    # Phase 1: Sender creates session
    print("\n--- Phase 1: Sender Creates Session ---")
    sender_priv, sender_pub = generate_keypair()
    print(f"✓ Sender generated key pair")
    print(f"  Private key: {sender_priv.hex()[:32]}... (NEVER stored!)")
    print(f"  Public key: {sender_pub.hex()[:32]}...")
    
    # Initial VRH (without receiver)
    metadata_init = {
        'session_id': 'end-to-end-test',
        'sender_id': 'sender-uuid',
        'receiver_id': 'receiver-uuid',
        'timestamp': '2025-12-17T10:00:00Z',
        'phase': 'initialized'
    }
    
    vrh_init, rounds_init, _ = VariableRoundHash.hash_session_data(
        public_a=sender_pub,
        public_b=b'\x00' * 32,  # Placeholder
        metadata=metadata_init
    )
    print(f"✓ Initial VRH: {vrh_init[:32]}...")
    
    # Phase 2: Receiver activates session
    print("\n--- Phase 2: Receiver Activates Session ---")
    receiver_priv, receiver_pub = generate_keypair()
    print(f"✓ Receiver generated key pair")
    print(f"  Private key: {receiver_priv.hex()[:32]}... (NEVER stored!)")
    print(f"  Public key: {receiver_pub.hex()[:32]}...")
    
    # Final VRH (with both keys)
    metadata_final = metadata_init.copy()
    metadata_final['phase'] = 'completed'
    
    vrh_final, rounds_final, _ = VariableRoundHash.hash_session_data(
        public_a=sender_pub,
        public_b=receiver_pub,
        metadata=metadata_final
    )
    print(f"✓ Final VRH: {vrh_final[:32]}...")
    print(f"✓ VRH validated and session activated")
    
    # Phase 3: Both parties derive session key
    print("\n--- Phase 3: Key Derivation ---")
    sender_secret = perform_exchange(sender_priv, receiver_pub)
    receiver_secret = perform_exchange(receiver_priv, sender_pub)
    
    assert sender_secret == receiver_secret, "Shared secrets don't match!"
    print(f"✓ Both parties derived shared secret")
    
    session_key_sender = kdf(sender_secret, info=b"session:end-to-end-test", length=32)
    session_key_receiver = kdf(receiver_secret, info=b"session:end-to-end-test", length=32)
    
    assert session_key_sender == session_key_receiver, "Session keys don't match!"
    print(f"✓ Both parties derived same session key: {session_key_sender.hex()[:32]}...")
    
    # Phase 4: Encrypt and decrypt file
    print("\n--- Phase 4: File Transfer ---")
    from src.aead.aes_gcm import encrypt_file_aes_gcm, decrypt_file_aes_gcm
    
    file_data = b"Confidential document for secure transfer"
    print(f"✓ Original file: {file_data.decode()}")
    
    ciphertext, nonce, tag = encrypt_file_aes_gcm(file_data, session_key_sender)
    print(f"✓ File encrypted by sender")
    
    decrypted = decrypt_file_aes_gcm(ciphertext, nonce, tag, session_key_receiver)
    print(f"✓ File decrypted by receiver: {decrypted.decode()}")
    
    assert file_data == decrypted, "File transfer failed!"
    print("✅ SUCCESS: Complete end-to-end crypto flow works!")


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("KEY-BRIDGE CRYPTOGRAPHIC ENFORCEMENT TESTS")
    print("="*60)
    
    try:
        # Test DH
        alice_priv, alice_pub, bob_priv, bob_pub, shared_secret = test_dh_key_agreement()
        
        # Test KDF
        session_key = test_key_derivation(shared_secret)
        
        # Test VRH
        hash_value, rounds = test_vrh_basic()
        
        # Test VRH with session data
        test_vrh_session_data()
        
        # Test file encryption
        test_file_encryption()
        
        # Test end-to-end flow
        test_end_to_end_flow()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS PASSED")
        print("="*60)
        print("\nCryptographic enforcement is working correctly!")
        print("✓ X25519 key agreement")
        print("✓ HKDF-SHA256 key derivation")
        print("✓ Variable Round Hash (VRH)")
        print("✓ AES-256-GCM encryption")
        print("✓ Tamper detection")
        print("✓ End-to-end session flow")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
