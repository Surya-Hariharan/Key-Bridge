"""
Test script to verify receiver can get key share for server approach sessions.
"""
import requests
import json

# Configuration
BASE_URL = "http://localhost:5000"

def test_receiver_key_share():
    """Test that receiver can retrieve key share from server approach session."""
    
    print("=" * 80)
    print("Testing Receiver Key Share Access")
    print("=" * 80)
    
    # Step 1: Login as sender
    print("\n1. Logging in as sender...")
    sender_login = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "admin@keybridge.com",
        "password": "Admin@12345"
    })
    
    if sender_login.status_code != 200:
        print(f"❌ Sender login failed: {sender_login.text}")
        return
    
    sender_token = sender_login.json()['token']
    print(f"✅ Sender logged in successfully")
    
    # Step 2: Create a session with server approach
    print("\n2. Creating session with server approach...")
    create_session = requests.post(
        f"{BASE_URL}/sessions",
        headers={"Authorization": f"Bearer {sender_token}"},
        json={
            "receiver_email": "yazhinisridharan2008@gmail.com",
            "approach": "server",
            "expires_in": 3600
        }
    )
    
    if create_session.status_code != 201:
        print(f"❌ Session creation failed: {create_session.text}")
        return
    
    session_data = create_session.json()
    session_id = session_data['session_id']
    key_share = session_data.get('key_share', 'NOT_PROVIDED')
    
    print(f"✅ Session created: {session_id}")
    print(f"   Key share in response: {key_share[:20]}..." if key_share != 'NOT_PROVIDED' else "   ⚠️ No key share in response")
    
    # Step 3: Login as receiver
    print("\n3. Logging in as receiver...")
    receiver_login = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "yazhinisridharan2008@gmail.com",
        "password": "Test@12345"
    })
    
    if receiver_login.status_code != 200:
        print(f"❌ Receiver login failed: {receiver_login.text}")
        print("   Make sure receiver account exists with this password")
        return
    
    receiver_token = receiver_login.json()['token']
    receiver_id = receiver_login.json()['user']['id']
    print(f"✅ Receiver logged in successfully (ID: {receiver_id})")
    
    # Step 4: Receiver retrieves key share
    print("\n4. Receiver retrieving key share from server...")
    get_key_share = requests.get(
        f"{BASE_URL}/sessions/{session_id}/key-share",
        headers={"Authorization": f"Bearer {receiver_token}"}
    )
    
    if get_key_share.status_code != 200:
        print(f"❌ Key share retrieval failed: {get_key_share.text}")
        response_data = get_key_share.json()
        print(f"   Error: {response_data.get('error', 'Unknown error')}")
        return
    
    key_share_data = get_key_share.json()
    retrieved_key = key_share_data.get('key_share', 'NOT_FOUND')
    
    print(f"✅ Key share retrieved successfully!")
    print(f"\n   Session ID: {key_share_data.get('session_id')}")
    print(f"   Approach: {key_share_data.get('approach')}")
    print(f"   Role: {key_share_data.get('role')}")
    print(f"   Retrieved Key: {retrieved_key[:30]}..." if retrieved_key != 'NOT_FOUND' else "   ❌ Key not found in response")
    print(f"   Warning: {key_share_data.get('warning', 'N/A')}")
    
    # Step 5: Verify keys match
    print("\n5. Verifying key integrity...")
    if key_share != 'NOT_PROVIDED' and retrieved_key != 'NOT_FOUND':
        if key_share == retrieved_key:
            print("✅ Keys match! Receiver got the correct key share.")
        else:
            print("❌ Keys don't match!")
            print(f"   Created: {key_share}")
            print(f"   Retrieved: {retrieved_key}")
    else:
        print("⚠️ Cannot verify - one or both keys missing")
    
    print("\n" + "=" * 80)
    print("Test Complete")
    print("=" * 80)

if __name__ == "__main__":
    try:
        test_receiver_key_share()
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
