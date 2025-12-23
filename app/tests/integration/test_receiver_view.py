"""
Test to verify receiver can see session data correctly
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import json

# Database connection parameters
DB_PARAMS = {
    'dbname': 'keybridge',
    'user': 'postgres',
    'password': 'Surya2006pgs',
    'host': 'localhost',
    'port': 5432
}

def test_receiver_session_view():
    """Test what the receiver sees for the session"""
    conn = psycopg2.connect(**DB_PARAMS, cursor_factory=RealDictCursor)
    cursor = conn.cursor()
    
    session_id = '25b90319-383a-4105-bc50-52064fb1e354'
    receiver_email = 'yazhinisridharan2008@gmail.com'
    
    # Get receiver's user ID
    cursor.execute("SELECT id FROM users WHERE email = %s", (receiver_email,))
    receiver = cursor.fetchone()
    receiver_id = receiver['id'] if receiver else None
    
    print("=" * 80)
    print("RECEIVER INFORMATION")
    print("=" * 80)
    print(f"Receiver Email: {receiver_email}")
    print(f"Receiver ID: {receiver_id}")
    print()
    
    # Get session data (simulating what backend returns)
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
        WHERE s.session_id = %s
    """
    
    cursor.execute(query, (session_id,))
    session = cursor.fetchone()
    
    if not session:
        print("❌ Session not found!")
        return
    
    print("=" * 80)
    print("SESSION DATA (What backend returns)")
    print("=" * 80)
    print(f"Session ID: {session['session_id']}")
    print(f"Sender ID: {session['sender_id']}")
    print(f"Receiver ID: {session['receiver_id']}")
    print(f"Sender Email: {session['sender_email']}")
    print(f"Receiver Email: {session['receiver_email']}")
    print(f"Status: {session['status']}")
    print(f"Approach: {session['approach']}")
    print()
    
    print("=" * 80)
    print("RECEIVER VIEW LOGIC CHECK")
    print("=" * 80)
    
    # Check if receiver matches
    is_receiver = (str(session['receiver_id']) == str(receiver_id))
    print(f"session.receiver_id == user.id: {is_receiver}")
    print(f"  session.receiver_id: {session['receiver_id']}")
    print(f"  user.id (receiver):  {receiver_id}")
    print(f"  Match: {is_receiver}")
    print()
    
    # Check approach
    is_server_approach = (session['approach'] == 'server')
    print(f"session.approach === 'server': {is_server_approach}")
    print()
    
    # Check status
    is_pending = (session['status'] == 'PENDING')
    print(f"session.status === 'PENDING': {is_pending}")
    print()
    
    # Final check
    should_show_join_section = is_receiver and is_pending
    should_show_server_key = is_receiver and is_server_approach
    
    print("=" * 80)
    print("DISPLAY LOGIC RESULT")
    print("=" * 80)
    print(f"Should show 'Join Session Details' section: {should_show_join_section}")
    print(f"  (isReceiver && status === 'PENDING')")
    print()
    print(f"Should show 'Show Key' button: {should_show_server_key}")
    print(f"  (isReceiver && isServerApproach)")
    print()
    
    if should_show_join_section and should_show_server_key:
        print("✅ PASS: Receiver should see the 'Show Key' button")
    else:
        print("❌ FAIL: Receiver won't see the 'Show Key' button")
        if not is_receiver:
            print("   Problem: receiver_id doesn't match user.id")
        if not is_pending:
            print("   Problem: session status is not PENDING")
        if not is_server_approach:
            print("   Problem: approach is not 'server'")
    
    print()
    print("=" * 80)
    print("KEY SHARE AVAILABILITY CHECK")
    print("=" * 80)
    
    # Check if key_share exists in metadata
    metadata = session.get('metadata', {})
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except:
            metadata = {}
    
    has_key_share_in_metadata = 'key_share' in metadata
    print(f"key_share in metadata: {has_key_share_in_metadata}")
    if has_key_share_in_metadata:
        print(f"  Key preview: {metadata['key_share'][:20]}...")
    
    # Check session.key_share field
    has_key_share_field = session.get('key_share') is not None
    print(f"session.key_share field: {has_key_share_field}")
    if has_key_share_field:
        print(f"  Key preview: {session['key_share'][:20] if session['key_share'] else 'NULL'}...")
    
    print()
    if has_key_share_in_metadata or has_key_share_field:
        print("✅ Key share exists - backend should be able to return it via /sessions/<id>/key-share endpoint")
    else:
        print("❌ No key share found - this is a problem!")
    
    cursor.close()
    conn.close()

if __name__ == '__main__':
    test_receiver_session_view()
