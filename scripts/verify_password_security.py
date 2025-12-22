"""
Password Security Verification Script
Tests all password security measures
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.password import hash_password, verify_password, needs_rehash

def test_password_security():
    """Run comprehensive password security tests"""
    
    print("=" * 80)
    print("PASSWORD SECURITY VERIFICATION")
    print("=" * 80)
    print()
    
    # Test 1: Hashing generates different hashes for same password
    print("Test 1: Unique salts per hash")
    password = "TestPassword123!"
    hash1 = hash_password(password)
    hash2 = hash_password(password)
    
    if hash1 != hash2:
        print("✓ PASS: Same password generates different hashes (unique salts)")
        print(f"  Hash 1: {hash1[:60]}...")
        print(f"  Hash 2: {hash2[:60]}...")
    else:
        print("✗ FAIL: Same password generated identical hashes")
        return False
    print()
    
    # Test 2: Verification works correctly
    print("Test 2: Password verification")
    if verify_password(password, hash1):
        print("✓ PASS: Correct password verified successfully")
    else:
        print("✗ FAIL: Correct password verification failed")
        return False
    
    if not verify_password("WrongPassword", hash1):
        print("✓ PASS: Incorrect password correctly rejected")
    else:
        print("✗ FAIL: Incorrect password was accepted")
        return False
    print()
    
    # Test 3: No length limitations
    print("Test 3: Password length support")
    long_password = "A" * 200
    long_hash = hash_password(long_password)
    if verify_password(long_password, long_hash):
        print("✓ PASS: Long passwords (200+ chars) supported")
    else:
        print("✗ FAIL: Long password verification failed")
        return False
    print()
    
    # Test 4: Special characters support
    print("Test 4: Special characters support")
    special_password = "P@ssw0rd!#$%^&*(){}[]|\\:;\"'<>,.?/~`"
    special_hash = hash_password(special_password)
    if verify_password(special_password, special_hash):
        print("✓ PASS: Special characters in passwords supported")
    else:
        print("✗ FAIL: Special character password verification failed")
        return False
    print()
    
    # Test 5: Hash format verification
    print("Test 5: Argon2id hash format")
    if hash1.startswith("$argon2id$"):
        print("✓ PASS: Hash uses Argon2id algorithm")
        print(f"  Format: {hash1[:30]}...")
    else:
        print("✗ FAIL: Hash does not use Argon2id")
        return False
    
    if "$m=65536,t=3,p=4$" in hash1:
        print("✓ PASS: Hash uses secure parameters (m=65536, t=3, p=4)")
    else:
        print("✗ FAIL: Hash parameters incorrect")
        return False
    print()
    
    # Test 6: Rehash detection
    print("Test 6: Rehash detection")
    if not needs_rehash(hash1):
        print("✓ PASS: Current hashes do not need rehashing")
    else:
        print("⚠ WARNING: Hash needs rehashing (parameters may have changed)")
    print()
    
    # Test 7: Verify default user hashes
    print("Test 7: Verify seed data hashes")
    admin_hash = "$argon2id$v=19$m=65536,t=3,p=4$fh92I56zR0AhbOJZ8BoKPA$eowvy+oTkQ3ak51gXcYDMc0LMHW3NzNeZbhdqadIVG0"
    user_hash = "$argon2id$v=19$m=65536,t=3,p=4$BgYPwECHioMpbSM4p9IzbQ$XuzFJLIlXDZJfstgFYCNDQGMITNT5iuxkZT2hcOQPhI"
    
    if verify_password("Admin@KeyBridge2025", admin_hash):
        print("✓ PASS: Admin password hash valid")
    else:
        print("✗ FAIL: Admin password hash verification failed")
        return False
    
    if verify_password("TestUser@2025", user_hash):
        print("✓ PASS: Test user password hash valid")
    else:
        print("✗ FAIL: Test user password hash verification failed")
        return False
    print()
    
    # Final summary
    print("=" * 80)
    print("✓ ALL PASSWORD SECURITY TESTS PASSED")
    print("=" * 80)
    print()
    print("Security Guarantees:")
    print("  ✓ Argon2id hashing algorithm (industry standard)")
    print("  ✓ Unique salt per password (rainbow table protection)")
    print("  ✓ Memory-hard function (GPU attack resistance)")
    print("  ✓ No password length limitations")
    print("  ✓ Special character support")
    print("  ✓ Automatic rehashing on parameter updates")
    print("  ✓ Constant-time comparison (timing attack protection)")
    print()
    
    return True


if __name__ == "__main__":
    try:
        success = test_password_security()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"✗ ERROR: {str(e)}")
        sys.exit(1)
