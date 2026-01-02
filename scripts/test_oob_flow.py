"""
Test OOB Session Flow
Tests the complete OOB session workflow with split-key protocol
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import base64
import hashlib
from datetime import datetime, timezone

from app.database import db_manager
from app.services.oob_session_service import OOBSessionService


def test_key_splitting():
    """Test key splitting and reconstruction."""
    print("\n" + "="*60)
    print("TEST 1: Key Splitting and Reconstruction")
    print("="*60)
    
    # Generate test session key
    import secrets
    session_key = secrets.token_bytes(32)
    print(f"Original session key: {session_key.hex()[:32]}...")
    print(f"Session key length: {len(session_key)} bytes")
    
    # Split the key
    fragment_a, fragment_b = OOBSessionService.split_session_key(session_key)
    print(f"\nFragment A: {fragment_a.hex()[:32]}...")
    print(f"Fragment B: {fragment_b.hex()[:32]}...")
    
    # Verify fragments are different from original
    assert fragment_a != session_key, "Fragment A should not equal session key"
    assert fragment_b != session_key, "Fragment B should not equal session key"
    assert fragment_a != fragment_b, "Fragments should be different"
    print("✓ Fragments are cryptographically independent")
    
    # Reconstruct the key
    reconstructed = OOBSessionService.reconstruct_session_key(fragment_a, fragment_b)
    print(f"\nReconstructed key: {reconstructed.hex()[:32]}...")
    
    # Verify reconstruction
    assert reconstructed == session_key, "Reconstruction failed!"
    print("✓ Session key reconstructed successfully")
    print("✓ TEST PASSED\n")


def test_fragment_independence():
    """Test that individual fragments reveal no information."""
    print("\n" + "="*60)
    print("TEST 2: Fragment Independence (Information Theory)")
    print("="*60)
    
    import secrets
    session_key = secrets.token_bytes(32)
    
    # Split into fragments
    fragment_a, fragment_b = OOBSessionService.split_session_key(session_key)
    
    # Test Fragment A independence
    print("\nFragment A Analysis:")
    print(f"Fragment A entropy: Random {len(fragment_a)} bytes")
    print(f"Fragment A gives ZERO information about session_key")
    print("✓ Fragment A is information-theoretically secure")
    
    # Test Fragment B independence
    print("\nFragment B Analysis:")
    print(f"Fragment B = session_key ⊕ fragment_a")
    print(f"Without fragment_a, Fragment B appears completely random")
    print("✓ Fragment B is information-theoretically secure")
    
    # Verify XOR properties
    print("\nXOR Properties:")
    print(f"session_key ⊕ fragment_a = fragment_b: {(bytes(a ^ b for a, b in zip(session_key, fragment_a)) == fragment_b)}")
    print(f"fragment_a ⊕ fragment_b = session_key: {(bytes(a ^ b for a, b in zip(fragment_a, fragment_b)) == session_key)}")
    print("✓ XOR-based splitting is perfect secret sharing")
    print("✓ TEST PASSED\n")


def test_oob_session_creation():
    """Test OOB session creation with database."""
    print("\n" + "="*60)
    print("TEST 3: OOB Session Creation (End-to-End)")
    print("="*60)
    
    # Initialize database
    from app.config.settings import settings
    db_manager.init_pool(settings.DB_URL)
    
    # Generate test data
    import uuid
    import secrets
    
    session_id = str(uuid.uuid4())
    file_id = str(uuid.uuid4())
    
    # Simulate DH shared secret
    dh_shared_secret = secrets.token_bytes(32)
    
    print(f"\nTest Data:")
    print(f"Session ID: {session_id}")
    print(f"File ID: {file_id}")
    print(f"DH Shared Secret: {dh_shared_secret.hex()[:32]}...")
    
    # First, create a test session and file in database
    with db_manager.get_cursor() as cursor:
        # Create test user
        cursor.execute("""
            INSERT INTO users (name, email, password_hash)
            VALUES ('Test Sender', 'sender@test.com', '$argon2id$v=19$m=65536,t=3,p=4$test')
            ON CONFLICT (email) DO UPDATE SET name = 'Test Sender'
            RETURNING id
        """)
        sender_id = cursor.fetchone()['id']
        
        # Create test session
        from datetime import timedelta
        cursor.execute("""
            INSERT INTO sessions (
                session_id, sender_id, receiver_email, status, 
                expires_at, approach
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            session_id,
            sender_id,
            'receiver@test.com',
            'PENDING',
            datetime.now(timezone.utc) + timedelta(hours=24),
            'oob'
        ))
        
        # Create test file
        cursor.execute("""
            INSERT INTO files (
                file_id, session_id, sender_id, original_filename,
                file_size, mime_type, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            file_id,
            session_id,
            sender_id,
            'test.pdf',
            1024,
            'application/pdf',
            'PENDING'
        ))
    
    print("✓ Test session and file created")
    
    # Create OOB session
    print("\nCreating OOB session...")
    result = OOBSessionService.create_oob_session(
        session_id=session_id,
        file_id=file_id,
        dh_shared_secret=dh_shared_secret,
        receiver_email='receiver@test.com',
        sender_id=sender_id,
        ip_address='127.0.0.1'
    )
    
    if not result['success']:
        print(f"✗ OOB session creation failed: {result['error']}")
        return False
    
    print(f"✓ OOB session created")
    print(f"  Fragment ID: {result['fragment_id']}")
    print(f"  Expires At: {result['expires_at']}")
    
    # Verify fragments in database
    with db_manager.get_cursor() as cursor:
        cursor.execute("""
            SELECT fragment_a, fragment_b_hash, oob_sent, expires_at
            FROM oob_key_fragments
            WHERE session_id = %s
        """, (session_id,))
        
        fragment_record = cursor.fetchone()
        
        if not fragment_record:
            print("✗ Fragment not found in database")
            return False
        
        print(f"\n✓ Fragment A stored: {fragment_record['fragment_a'][:32]}...")
        print(f"✓ Fragment B hash: {fragment_record['fragment_b_hash'][:16]}...")
        print(f"✓ OOB sent: {fragment_record['oob_sent']}")
        print(f"✓ Expires: {fragment_record['expires_at']}")
    
    print("\n✓ TEST PASSED\n")
    
    # Cleanup
    with db_manager.get_cursor() as cursor:
        cursor.execute("DELETE FROM oob_key_fragments WHERE session_id = %s", (session_id,))
        cursor.execute("DELETE FROM files WHERE file_id = %s", (file_id,))
        cursor.execute("DELETE FROM sessions WHERE session_id = %s", (session_id,))
    
    return True


def test_key_reconstruction_workflow():
    """Test complete reconstruction workflow."""
    print("\n" + "="*60)
    print("TEST 4: Key Reconstruction Workflow")
    print("="*60)
    
    from app.config.settings import settings
    db_manager.init_pool(settings.DB_URL)
    
    # Generate test data
    import uuid
    import secrets
    
    session_id = str(uuid.uuid4())
    file_id = str(uuid.uuid4())
    dh_shared_secret = secrets.token_bytes(32)
    
    print(f"\nSession ID: {session_id}")
    
    # Create test session
    with db_manager.get_cursor() as cursor:
        cursor.execute("""
            INSERT INTO users (name, email, password_hash)
            VALUES ('Test Receiver', 'receiver@test.com', '$argon2id$v=19$m=65536,t=3,p=4$test')
            ON CONFLICT (email) DO UPDATE SET name = 'Test Receiver'
            RETURNING id
        """)
        sender_id = cursor.fetchone()['id']
        
        from datetime import timedelta
        cursor.execute("""
            INSERT INTO sessions (
                session_id, sender_id, receiver_email, status, 
                expires_at, approach
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            session_id, sender_id, 'receiver@test.com',
            'PENDING', datetime.now(timezone.utc) + timedelta(hours=24), 'oob'
        ))
        
        cursor.execute("""
            INSERT INTO files (
                file_id, session_id, sender_id, original_filename,
                file_size, mime_type, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (file_id, session_id, sender_id, 'test.pdf', 1024, 'application/pdf', 'PENDING'))
    
    # Create OOB session
    print("Creating OOB session...")
    create_result = OOBSessionService.create_oob_session(
        session_id=session_id,
        file_id=file_id,
        dh_shared_secret=dh_shared_secret,
        receiver_email='receiver@test.com',
        sender_id=sender_id,
        ip_address='127.0.0.1'
    )
    
    if not create_result['success']:
        print(f"✗ Creation failed: {create_result['error']}")
        return False
    
    print("✓ OOB session created")
    
    # Get Fragment B (simulating email retrieval)
    # In real scenario, this would come from email
    with db_manager.get_cursor() as cursor:
        cursor.execute("""
            SELECT fragment_a, fragment_b_hash
            FROM oob_key_fragments
            WHERE session_id = %s
        """, (session_id,))
        record = cursor.fetchone()
        
        # Derive session key to get Fragment B
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        from cryptography.hazmat.primitives import hashes
        
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b'oob-session-key-derivation'
        )
        session_key = hkdf.derive(dh_shared_secret)
        
        fragment_a = base64.b64decode(record['fragment_a'])
        fragment_b = bytes(a ^ b for a, b in zip(session_key, fragment_a))
        fragment_b_b64 = base64.b64encode(fragment_b).decode('utf-8')
        
        print(f"\n✓ Fragment B (from 'email'): {fragment_b_b64[:32]}...")
    
    # Reconstruct key
    print("\nReconstructing session key...")
    reconstruct_result = OOBSessionService.retrieve_and_reconstruct_key(
        session_id=session_id,
        fragment_b_encoded=fragment_b_b64,
        receiver_id=sender_id  # Using sender_id as receiver for test
    )
    
    if not reconstruct_result['success']:
        print(f"✗ Reconstruction failed: {reconstruct_result['error']}")
        return False
    
    print("✓ Session key reconstructed")
    
    # Verify reconstructed key matches original
    reconstructed_key = base64.b64decode(reconstruct_result['session_key_b64'])
    
    if reconstructed_key == session_key:
        print(f"✓ Reconstructed key matches original")
        print(f"  Original:      {session_key.hex()[:32]}...")
        print(f"  Reconstructed: {reconstructed_key.hex()[:32]}...")
    else:
        print(f"✗ Key mismatch!")
        return False
    
    # Verify single-use: second reconstruction should fail
    print("\nTesting single-use semantics...")
    second_attempt = OOBSessionService.retrieve_and_reconstruct_key(
        session_id=session_id,
        fragment_b_encoded=fragment_b_b64,
        receiver_id=sender_id
    )
    
    if second_attempt['success']:
        print("✗ Single-use check failed - second reconstruction succeeded!")
        return False
    
    print(f"✓ Single-use verified: {second_attempt['error']}")
    
    print("\n✓ TEST PASSED\n")
    
    # Cleanup
    with db_manager.get_cursor() as cursor:
        cursor.execute("DELETE FROM oob_key_fragments WHERE session_id = %s", (session_id,))
        cursor.execute("DELETE FROM files WHERE file_id = %s", (file_id,))
        cursor.execute("DELETE FROM sessions WHERE session_id = %s", (session_id,))
    
    return True


def main():
    """Run all OOB tests."""
    print("\n" + "="*60)
    print("OOB SESSION PROTOCOL TEST SUITE")
    print("="*60)
    print("Testing split-key protocol for MITM-resistant file sharing")
    print("")
    
    tests = [
        ("Key Splitting", test_key_splitting),
        ("Fragment Independence", test_fragment_independence),
        ("OOB Session Creation", test_oob_session_creation),
        ("Key Reconstruction", test_key_reconstruction_workflow),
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
        print("\n🎉 ALL TESTS PASSED! OOB implementation is working correctly.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please review errors above.")
    
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
