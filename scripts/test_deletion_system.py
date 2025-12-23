"""
Test script for session deletion functionality
Tests both single and bulk deletion with database verification
"""
import requests
import json
import sys
from datetime import datetime

# Configuration
API_BASE = "http://localhost:5000"
TEST_EMAIL = "lakshanrajagopal2008@gmail.com"
TEST_PASSWORD = "LakshanSurya08@"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

# Step 1: Login
print_info("Step 1: Logging in...")
try:
    response = requests.post(f"{API_BASE}/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    
    if response.status_code == 200:
        data = response.json()
        access_token = data['access_token']
        user_id = data['user']['user_id']
        print_success(f"Logged in as {TEST_EMAIL}")
        print_info(f"User ID: {user_id}")
    else:
        print_error(f"Login failed: {response.json()}")
        sys.exit(1)
except Exception as e:
    print_error(f"Login error: {e}")
    sys.exit(1)

headers = {"Authorization": f"Bearer {access_token}"}

# Step 2: Get existing sessions
print_info("\nStep 2: Fetching existing sessions...")
try:
    response = requests.get(f"{API_BASE}/sessions/my-sessions", headers=headers)
    
    if response.status_code == 200:
        sessions = response.json()['sessions']
        print_success(f"Found {len(sessions)} existing sessions")
        
        sender_sessions = [s for s in sessions if s['sender_id'] == user_id]
        print_info(f"You are the sender of {len(sender_sessions)} sessions")
        
        for session in sender_sessions[:3]:
            print(f"  - {session['session_id'][:8]}... ({session['status']})")
    else:
        print_error(f"Failed to fetch sessions: {response.status_code}")
except Exception as e:
    print_error(f"Error fetching sessions: {e}")
    sessions = []
    sender_sessions = []

# Step 3: Test single session deletion
print_info("\nStep 3: Testing single session deletion...")
if sender_sessions and len(sender_sessions) > 0:
    test_session = sender_sessions[0]
    session_id = test_session['session_id']
    
    print_info(f"Deleting session: {session_id[:8]}...")
    
    try:
        response = requests.delete(
            f"{API_BASE}/sessions/{session_id}/delete",
            headers=headers,
            json={"reason": "Testing single deletion"}
        )
        
        if response.status_code == 200:
            print_success("Single deletion successful!")
            print_info(f"Response: {response.json()['message']}")
            
            # Verify in archive
            import psycopg2
            try:
                conn = psycopg2.connect(
                    host="localhost",
                    database="keybridge",
                    user="postgres",
                    password="Surya2008@"
                )
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT session_id, deleted_by, deletion_reason, deleted_at
                    FROM deleted_sessions_archive
                    WHERE session_id = %s
                """, (session_id,))
                
                result = cur.fetchone()
                if result:
                    print_success("Session found in archive!")
                    print(f"  Deleted by: {result[1]}")
                    print(f"  Reason: {result[2]}")
                    print(f"  Deleted at: {result[3]}")
                else:
                    print_error("Session NOT found in archive!")
                
                cur.close()
                conn.close()
            except Exception as e:
                print_warning(f"Could not verify archive (needs psycopg2): {e}")
        else:
            print_error(f"Single deletion failed: {response.status_code}")
            print_error(response.json())
    except Exception as e:
        print_error(f"Error during single deletion: {e}")
else:
    print_warning("No sender sessions available for testing single deletion")

# Step 4: Create test sessions for bulk delete
print_info("\nStep 4: Creating test sessions for bulk deletion...")
created_session_ids = []

for i in range(3):
    try:
        response = requests.post(
            f"{API_BASE}/sessions",
            headers=headers,
            json={
                "receiver_email": f"test{i+1}@example.com",
                "key_exchange_approach": "server",
                "max_downloads": 5,
                "key_expiry_hours": 24
            }
        )
        
        if response.status_code == 201:
            session_data = response.json()
            session_id = session_data['session']['session_id']
            created_session_ids.append(session_id)
            print_success(f"Created session {i+1}: {session_id[:8]}...")
        else:
            print_error(f"Failed to create session {i+1}: {response.status_code}")
    except Exception as e:
        print_error(f"Error creating session {i+1}: {e}")

# Step 5: Test bulk deletion
print_info(f"\nStep 5: Testing bulk deletion of {len(created_session_ids)} sessions...")

if len(created_session_ids) > 0:
    try:
        response = requests.post(
            f"{API_BASE}/sessions/bulk-delete",
            headers=headers,
            json={
                "session_ids": created_session_ids,
                "reason": "Testing bulk deletion"
            }
        )
        
        if response.status_code in [200, 207]:
            result = response.json()
            summary = result['summary']
            
            print_success(f"Bulk deletion completed!")
            print(f"  Total: {summary['total']}")
            print(f"  Successful: {summary['successful']}")
            print(f"  Failed: {summary['failed']}")
            
            if summary['failed'] > 0:
                print_warning("Some deletions failed:")
                for res in result['results']:
                    if not res['success']:
                        print(f"  - {res['session_id'][:8]}: {res['error']}")
        else:
            print_error(f"Bulk deletion failed: {response.status_code}")
            print_error(response.json())
    except Exception as e:
        print_error(f"Error during bulk deletion: {e}")
else:
    print_warning("No sessions created for bulk deletion test")

# Step 6: Verify archive count
print_info("\nStep 6: Verifying archive table...")
try:
    import psycopg2
    conn = psycopg2.connect(
        host="localhost",
        database="keybridge",
        user="postgres",
        password="Surya2008@"
    )
    cur = conn.cursor()
    
    # Count total archived sessions
    cur.execute("SELECT COUNT(*) FROM deleted_sessions_archive")
    total_archived = cur.fetchone()[0]
    print_success(f"Total archived sessions: {total_archived}")
    
    # Get recent deletions
    cur.execute("""
        SELECT session_id, deletion_reason, deleted_at
        FROM deleted_sessions_archive
        ORDER BY deleted_at DESC
        LIMIT 5
    """)
    
    recent = cur.fetchall()
    print_info("Recent deletions:")
    for rec in recent:
        print(f"  - {rec[0]}: {rec[1]} at {rec[2]}")
    
    cur.close()
    conn.close()
except Exception as e:
    print_warning(f"Could not verify archive: {e}")

# Step 7: Check materialized view
print_info("\nStep 7: Checking materialized view statistics...")
try:
    import psycopg2
    conn = psycopg2.connect(
        host="localhost",
        database="keybridge",
        user="postgres",
        password="Surya2008@"
    )
    cur = conn.cursor()
    
    cur.execute("""
        SELECT 
            email,
            sessions_created,
            active_sessions,
            pending_sessions,
            completed_sessions
        FROM user_session_summary
        WHERE user_id = %s
    """, (user_id,))
    
    result = cur.fetchone()
    if result:
        print_success(f"User statistics for {result[0]}:")
        print(f"  Sessions created: {result[1]}")
        print(f"  Active: {result[2]}")
        print(f"  Pending: {result[3]}")
        print(f"  Completed: {result[4]}")
    else:
        print_warning("No statistics found for user")
    
    cur.close()
    conn.close()
except Exception as e:
    print_warning(f"Could not check statistics: {e}")

print_info("\n" + "="*50)
print_success("All tests completed!")
print_info("="*50)
