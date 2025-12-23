"""Test crypto initialization for session creation"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.dh.dh_keygen import generate_keypair
from src.dh.dh_exchange import perform_exchange
from app.services.crypto_enforcement_service import CryptoEnforcementService
from app.database import db_manager
import uuid

def test_dh_key_generation():
    """Test DH key generation"""
    print("=" * 80)
    print("Testing DH Key Generation")
    print("=" * 80)
    
    try:
        # Test key generation
        private_key, public_key = generate_keypair()
        print(f"✅ Generated DH key pair")
        print(f"   Private key length: {len(private_key)} bytes")
        print(f"   Public key length: {len(public_key)} bytes")
        print(f"   Public key (hex): {public_key.hex()[:32]}...")
        
        # Generate another pair for exchange
        private_key_2, public_key_2 = generate_keypair()
        print(f"\n✅ Generated second DH key pair")
        
        # Test exchange
        shared_secret_1 = perform_exchange(private_key, public_key_2)
        shared_secret_2 = perform_exchange(private_key_2, public_key)
        
        print(f"\n✅ Performed DH exchange")
        print(f"   Shared secret 1 length: {len(shared_secret_1)} bytes")
        print(f"   Shared secret 2 length: {len(shared_secret_2)} bytes")
        print(f"   Shared secrets match: {shared_secret_1 == shared_secret_2}")
        
        if shared_secret_1 == shared_secret_2:
            print(f"   ✅ DH exchange successful!")
            print(f"   Shared secret (hex): {shared_secret_1.hex()[:32]}...")
        else:
            print(f"   ❌ DH exchange failed - secrets don't match")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def test_session_crypto_initialization():
    """Test session crypto initialization"""
    print("\n" + "=" * 80)
    print("Testing Session Crypto Initialization")
    print("=" * 80)
    
    try:
        # Create a test session ID
        session_id = str(uuid.uuid4())
        sender_id = str(uuid.uuid4())
        receiver_id = str(uuid.uuid4())
        
        print(f"\n📝 Test session: {session_id}")
        print(f"   Sender: {sender_id}")
        print(f"   Receiver: {receiver_id}")
        
        # Initialize crypto
        result = CryptoEnforcementService.initialize_session_crypto(
            session_id=session_id,
            sender_id=sender_id,
            receiver_id=receiver_id
        )
        
        print(f"\n✅ Crypto initialization successful")
        print(f"   Public key length: {len(result['public_key'])} bytes")
        print(f"   Private key length: {len(result['private_key'])} bytes")
        print(f"   VRH hash: {result['vrh_hash'][:32]}...")
        print(f"   VRH rounds: {result['rounds']}")
        
        # Verify data in database
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                "SELECT public_a FROM dh_keys WHERE session_id = %s",
                (session_id,)
            )
            dh_record = cursor.fetchone()
            
            if dh_record:
                print(f"\n✅ DH key stored in database")
                print(f"   Stored public key matches: {dh_record['public_a'] == result['public_key']}")
            else:
                print(f"\n❌ DH key not found in database")
            
            cursor.execute(
                "SELECT hash_value, rounds FROM vrh_records WHERE session_id = %s",
                (session_id,)
            )
            vrh_record = cursor.fetchone()
            
            if vrh_record:
                print(f"\n✅ VRH record stored in database")
                print(f"   Hash matches: {vrh_record['hash_value'] == result['vrh_hash']}")
                print(f"   Rounds match: {vrh_record['rounds'] == result['rounds']}")
            else:
                print(f"\n❌ VRH record not found in database")
                
        # Cleanup
        with db_manager.get_cursor() as cursor:
            cursor.execute("DELETE FROM dh_keys WHERE session_id = %s", (session_id,))
            cursor.execute("DELETE FROM vrh_records WHERE session_id = %s", (session_id,))
        print(f"\n🧹 Cleaned up test data")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_dh_key_generation()
    test_session_crypto_initialization()
    print("\n" + "=" * 80)
    print("Tests Complete")
    print("=" * 80)
