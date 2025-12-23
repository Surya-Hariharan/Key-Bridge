"""
Test script to verify the shared_secret field is correctly set for PENDING server approach sessions
"""

import psycopg2
from psycopg2.extras import RealDictCursor

# Database connection parameters
DB_PARAMS = {
    'dbname': 'keybridge',
    'user': 'postgres',
    'password': 'Surya2006pgs',
    'host': 'localhost',
    'port': 5432
}

def test_session_query():
    """Test the SQL query that the backend uses"""
    conn = psycopg2.connect(**DB_PARAMS, cursor_factory=RealDictCursor)
    cursor = conn.cursor()
    
    query = """
        SELECT 
            s.session_id, s.sender_id, s.receiver_id, s.receiver_email, s.sender_email,
            s.status, s.file_name, s.file_size, s.created_at, s.expires_at, 
            s.approach, s.metadata, s.key_share,
            dh.public_a, dh.public_b, dh.exchange_method,
            v.hash_value as vrh_hash
        FROM sessions s
        LEFT JOIN dh_keys dh ON s.session_id = dh.session_id
        LEFT JOIN vrh_records v ON s.session_id = v.session_id
        ORDER BY s.created_at DESC
        LIMIT 1
    """
    
    cursor.execute(query)
    session = cursor.fetchone()
    
    if not session:
        print("❌ No sessions found in database")
        return
    
    print("=" * 80)
    print("DATABASE QUERY RESULT")
    print("=" * 80)
    print(f"Session ID: {session['session_id']}")
    print(f"Approach: {session['approach']}")
    print(f"Status: {session['status']}")
    print(f"Sender Email: {session['sender_email']}")
    print(f"Receiver Email: {session['receiver_email']}")
    print()
    
    print("CRYPTO STATE:")
    print(f"  Has public_a (sender key): {session['public_a'] is not None}")
    print(f"  Has public_b (receiver key): {session['public_b'] is not None}")
    print(f"  Has VRH hash: {session['vrh_hash'] is not None}")
    print()
    
    # Apply the backend logic
    approach = session.get('approach', 'oob')
    has_sender_key = bool(session.get('public_a'))
    has_receiver_key = bool(session.get('public_b'))
    has_vrh = bool(session.get('vrh_hash'))
    
    print("BACKEND LOGIC EVALUATION:")
    print(f"  Approach: {approach}")
    print()
    
    if approach == 'server':
        if has_sender_key and has_receiver_key:
            shared_secret = 'ESTABLISHED'
            crypto_ready = True
            explanation = "Both sender and receiver keys exist - DH exchange complete"
        elif has_sender_key and has_vrh:
            shared_secret = 'INITIALIZED (Waiting for receiver)'
            crypto_ready = True
            explanation = "Sender key + VRH exist - crypto initialized on sender side"
        else:
            shared_secret = None
            crypto_ready = False
            explanation = "Crypto not properly initialized"
    elif approach == 'oob':
        if has_sender_key and has_receiver_key:
            shared_secret = 'ESTABLISHED'
            crypto_ready = True
            explanation = "Both keys exist - DH exchange complete"
        elif has_sender_key and has_vrh:
            shared_secret = 'Key sent via email'
            crypto_ready = True
            explanation = "Sender key + VRH exist - key sent via email"
        else:
            shared_secret = None
            crypto_ready = False
            explanation = "Crypto not properly initialized"
    else:
        if has_sender_key and has_receiver_key:
            shared_secret = 'ESTABLISHED'
            crypto_ready = True
            explanation = "Both keys exist"
        else:
            shared_secret = None
            crypto_ready = False
            explanation = "Keys missing"
    
    print("RESULT:")
    print(f"  shared_secret: {shared_secret}")
    print(f"  crypto_ready: {crypto_ready}")
    print(f"  Explanation: {explanation}")
    print()
    
    # Expected result
    print("=" * 80)
    print("EXPECTED BEHAVIOR:")
    print("=" * 80)
    if approach == 'server' and session['status'] == 'PENDING':
        print("✅ For a PENDING server approach session, shared_secret should be:")
        print("   'INITIALIZED (Waiting for receiver)' because:")
        print("   - Sender's DH key exists (public_a)")
        print("   - VRH record exists")
        print("   - Receiver hasn't joined yet (public_b is NULL)")
        print()
        if shared_secret == 'INITIALIZED (Waiting for receiver)':
            print("✅ PASS: shared_secret is correctly set!")
        else:
            print(f"❌ FAIL: shared_secret is '{shared_secret}' instead of 'INITIALIZED (Waiting for receiver)'")
    elif approach == 'oob' and session['status'] == 'PENDING':
        print("✅ For a PENDING OOB approach session, shared_secret should be:")
        print("   'Key sent via email' because:")
        print("   - Sender's DH key exists (public_a)")
        print("   - VRH record exists")
        print("   - Key is sent via email, not through server")
        print()
        if shared_secret == 'Key sent via email':
            print("✅ PASS: shared_secret is correctly set!")
        else:
            print(f"❌ FAIL: shared_secret is '{shared_secret}' instead of 'Key sent via email'")
    
    cursor.close()
    conn.close()

if __name__ == '__main__':
    test_session_query()
