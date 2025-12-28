"""
Test file upload during session creation
"""
import requests
import json

# Login first
login_url = "http://localhost:5000/auth/login"
login_data = {
    "email": "yazhinisridharan2008@gmail.com",
    "password": "Password@123"
}

print("🔐 Logging in...")
response = requests.post(login_url, json=login_data)
if response.status_code != 200:
    print(f"❌ Login failed: {response.text}")
    exit(1)

token = response.json()['access_token']
print(f"✅ Login successful! Token: {token[:20]}...")

# Create session with file
create_url = "http://localhost:5000/sessions/create"
headers = {
    "Authorization": f"Bearer {token}"
}

# Create a test file
test_file_content = b"This is a test file for encryption!\nLine 2\nLine 3"
test_file_name = "test_upload.txt"

files = {
    'files': (test_file_name, test_file_content, 'text/plain')
}

data = {
    'sender_email': 'yazhinisridharan2008@gmail.com',
    'receiver_email': 'lakshanrajagopal2008@gmail.com',
    'message': 'Test message with file',
    'approach': 'server',
    'expires_hours': '24'
}

print(f"\n📤 Creating session with file: {test_file_name} ({len(test_file_content)} bytes)")
response = requests.post(create_url, headers=headers, files=files, data=data)

if response.status_code not in [200, 201]:
    print(f"❌ Session creation failed: {response.status_code}")
    print(f"Response: {response.text}")
    exit(1)

session_data = response.json()
session_id = session_data.get('session', {}).get('session_id')
print(f"✅ Session created: {session_id}")
file_count = session_data.get('session', {}).get('file_count', 0)
print(f"File count in response: {file_count}")
print(json.dumps(session_data, indent=2))

# Now check if files are in database
print(f"\n🔍 Checking encrypted_files table for session {session_id}...")
import sys
sys.path.insert(0, '.')
from app.database import db_manager

db_manager.init_pool('postgresql://postgres:Surya2006pgs@localhost:5432/keybridge')

with db_manager.get_cursor() as cursor:
    cursor.execute(
        'SELECT id, original_filename, file_size_bytes, content_type FROM encrypted_files WHERE session_id = %s',
        (session_id,)
    )
    files = cursor.fetchall()
    
    if files:
        print(f"✅ Found {len(files)} file(s) in database!")
        for f in files:
            print(f"  - {f['original_filename']} ({f['file_size_bytes']} bytes, {f['content_type']})")
    else:
        print(f"❌ NO FILES FOUND in database for session {session_id}")
        print("This confirms the encryption code is not executing properly!")

db_manager.close_pool()
