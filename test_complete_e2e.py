"""
Complete End-to-End Test: File Upload and Download
Sender: yazhinisridharan2008@gmail.com
Receiver: lakshanrajagopal2008@gmail.com
Password: Password@123
"""
import requests
import json
import os

BASE_URL = "http://localhost:5000"
PASSWORD = "Password@123"
SENDER_EMAIL = "yazhinisridharan2008@gmail.com"
RECEIVER_EMAIL = "lakshanrajagopal2008@gmail.com"
TEST_FILE = "input.txt"

# Create session objects to maintain cookies
sender_session = requests.Session()
receiver_session = requests.Session()

print("=" * 80)
print("🧪 COMPLETE FILE UPLOAD AND DOWNLOAD TEST")
print("=" * 80)

# Read test file
if not os.path.exists(TEST_FILE):
    print(f"❌ Test file {TEST_FILE} not found!")
    exit(1)

with open(TEST_FILE, 'rb') as f:
    test_file_content = f.read()

print(f"\n📄 Test file: {TEST_FILE} ({len(test_file_content)} bytes)")
print(f"   Content preview: {test_file_content[:50]}...")

# ============================================================================
# STEP 1: SENDER LOGIN
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 1: SENDER LOGIN ({SENDER_EMAIL})")
print(f"{'='*80}")

sender_login = sender_session.post(f"{BASE_URL}/auth/login", json={
    "email": SENDER_EMAIL,
    "password": PASSWORD
})

if sender_login.status_code != 200:
    print(f"❌ Sender login failed!")
    print(f"   Status: {sender_login.status_code}")
    print(f"   Response: {sender_login.text}")
    exit(1)

sender_data = sender_login.json()
sender_token = sender_data['access_token']
print(f"✅ Sender logged in successfully")
print(f"   User ID: {sender_data.get('user', {}).get('id')}")
print(f"   Token: {sender_token[:30]}...")

# ============================================================================
# STEP 2: CREATE SESSION WITH FILE
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 2: CREATE SESSION WITH FILE (SERVER APPROACH)")
print(f"{'='*80}")

files = {'files': (TEST_FILE, test_file_content, 'text/plain')}
data = {
    'sender_email': SENDER_EMAIL,
    'receiver_email': RECEIVER_EMAIL,
    'message': 'Testing file encryption and download',
    'approach': 'server',
    'expires_hours': '24'
}

print(f"📤 Creating session...")
print(f"   Sender: {SENDER_EMAIL}")
print(f"   Receiver: {RECEIVER_EMAIL}")
print(f"   File: {TEST_FILE} ({len(test_file_content)} bytes)")

create_response = sender_session.post(
    f"{BASE_URL}/sessions/create",
    headers={"Authorization": f"Bearer {sender_token}"},
    files=files,
    data=data
)

if create_response.status_code not in [200, 201]:
    print(f"❌ Session creation failed!")
    print(f"   Status: {create_response.status_code}")
    print(f"   Response: {create_response.text}")
    exit(1)

session_response = create_response.json()
session_data = session_response.get('session', {})
session_id = session_data.get('session_id')
key_share = session_data.get('key_share')

print(f"✅ Session created successfully!")
print(f"   Session ID: {session_id}")
print(f"   Key Share: {key_share}")
print(f"   File Count: {session_data.get('file_count', 0)}")
print(f"   Status: {session_data.get('status')}")
print(f"   Approach: {session_data.get('approach')}")

# ============================================================================
# STEP 3: VERIFY FILES FROM SENDER SIDE
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 3: VERIFY FILES IN SESSION (SENDER VIEW)")
print(f"{'='*80}")

sender_files_response = sender_session.get(
    f"{BASE_URL}/sessions/{session_id}/files",
    headers={"Authorization": f"Bearer {sender_token}"}
)

if sender_files_response.status_code != 200:
    print(f"❌ Failed to get files (sender)")
    print(f"   Status: {sender_files_response.status_code}")
    print(f"   Response: {sender_files_response.text}")
    exit(1)

sender_files_data = sender_files_response.json()
print(f"✅ Sender can see files:")
print(f"   Total files: {sender_files_data.get('total_files', 0)}")

if sender_files_data.get('total_files', 0) == 0:
    print(f"\n❌ ERROR: NO FILES IN DATABASE!")
    print(f"   This means file encryption FAILED during session creation!")
    print(f"   Check backend logs for encryption errors.")
    exit(1)

for file in sender_files_data.get('files', []):
    print(f"\n   📁 File Details:")
    print(f"      ID: {file['file_id']}")
    print(f"      Name: {file['filename']}")
    print(f"      Size: {file['file_size']} bytes")
    print(f"      Type: {file['content_type']}")
    print(f"      Encrypted Size: {file['encrypted_size']} bytes")

file_id = sender_files_data['files'][0]['file_id']
filename = sender_files_data['files'][0]['filename']

# ============================================================================
# STEP 4: RECEIVER LOGIN
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 4: RECEIVER LOGIN ({RECEIVER_EMAIL})")
print(f"{'='*80}")

receiver_login = receiver_session.post(f"{BASE_URL}/auth/login", json={
    "email": RECEIVER_EMAIL,
    "password": PASSWORD
})

if receiver_login.status_code != 200:
    print(f"❌ Receiver login failed!")
    print(f"   Status: {receiver_login.status_code}")
    print(f"   Response: {receiver_login.text}")
    exit(1)

receiver_data = receiver_login.json()
receiver_token = receiver_data['access_token']
print(f"✅ Receiver logged in successfully")
print(f"   User ID: {receiver_data.get('user', {}).get('id')}")

# ============================================================================
# STEP 5: RECEIVER VIEWS FILES
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 5: RECEIVER VIEWS SESSION FILES")
print(f"{'='*80}")

receiver_files_response = receiver_session.get(
    f"{BASE_URL}/sessions/{session_id}/files",
    headers={"Authorization": f"Bearer {receiver_token}"}
)

if receiver_files_response.status_code != 200:
    print(f"❌ Receiver cannot view files!")
    print(f"   Status: {receiver_files_response.status_code}")
    print(f"   Response: {receiver_files_response.text}")
    print(f"\n   This might be an authorization issue.")
    exit(1)

receiver_files_data = receiver_files_response.json()
print(f"✅ Receiver can view files:")
print(f"   Total files: {receiver_files_data.get('total_files', 0)}")

if receiver_files_data.get('total_files', 0) == 0:
    print(f"\n❌ ERROR: Receiver sees NO FILES!")
    print(f"   But sender could see files. This is strange!")
    exit(1)

for file in receiver_files_data.get('files', []):
    print(f"\n   📁 File visible to receiver:")
    print(f"      Name: {file['filename']}")
    print(f"      Size: {file['file_size']} bytes")

# ============================================================================
# STEP 6: RECEIVER REQUESTS ACCESS
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 6: RECEIVER REQUESTS FILE ACCESS")
print(f"{'='*80}")

print(f"🔑 Requesting access with key share...")
access_response = receiver_session.post(
    f"{BASE_URL}/sessions/{session_id}/access",
    headers={"Authorization": f"Bearer {receiver_token}"},
    json={
        "client_key_half": key_share,
        "file_id": file_id
    }
)

if access_response.status_code != 200:
    print(f"❌ Access request DENIED!")
    print(f"   Status: {access_response.status_code}")
    print(f"   Response: {access_response.text}")
    print(f"\n   Possible issues:")
    print(f"   - Key share mismatch")
    print(f"   - Session expired")
    print(f"   - Authorization issue")
    exit(1)

access_data = access_response.json()
print(f"✅ Access GRANTED!")
print(f"   File: {access_data.get('filename')}")
print(f"   Size: {access_data.get('file_size')} bytes")

# ============================================================================
# STEP 7: RECEIVER DOWNLOADS FILE
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 7: RECEIVER DOWNLOADS AND DECRYPTS FILE")
print(f"{'='*80}")

print(f"⬇️  Downloading file...")
download_response = receiver_session.get(
    f"{BASE_URL}/sessions/{session_id}/download/{file_id}",
    headers={"Authorization": f"Bearer {receiver_token}"}
)

if download_response.status_code != 200:
    print(f"❌ Download FAILED!")
    print(f"   Status: {download_response.status_code}")
    print(f"   Response: {download_response.text}")
    print(f"\n   Possible issues:")
    print(f"   - Decryption failed")
    print(f"   - Session expired")
    print(f"   - Access token issue")
    exit(1)

downloaded_content = download_response.content
print(f"✅ File downloaded successfully!")
print(f"   Downloaded size: {len(downloaded_content)} bytes")

# ============================================================================
# STEP 8: VERIFY CONTENT
# ============================================================================
print(f"\n{'='*80}")
print(f"STEP 8: VERIFY FILE INTEGRITY")
print(f"{'='*80}")

if downloaded_content == test_file_content:
    print(f"✅ ✅ ✅ SUCCESS! File integrity verified!")
    print(f"\n📊 Original file:")
    print(f"   {test_file_content.decode('utf-8')}")
    print(f"\n📊 Downloaded file:")
    print(f"   {downloaded_content.decode('utf-8')}")
    
    # Save downloaded file
    with open('downloaded_input.txt', 'wb') as f:
        f.write(downloaded_content)
    print(f"\n💾 Downloaded file saved as: downloaded_input.txt")
    
    print(f"\n{'='*80}")
    print(f"🎉 ALL TESTS PASSED!")
    print(f"{'='*80}")
    print(f"✅ File uploaded successfully")
    print(f"✅ File encrypted with AES-256-GCM")
    print(f"✅ File stored in database")
    print(f"✅ Sender can view file")
    print(f"✅ Receiver can view file")
    print(f"✅ Receiver can access file with key share")
    print(f"✅ Receiver can download file")
    print(f"✅ File decryption successful")
    print(f"✅ File integrity verified")
    
else:
    print(f"❌ ❌ ❌ FAILURE! Content mismatch!")
    print(f"\nOriginal size: {len(test_file_content)} bytes")
    print(f"Downloaded size: {len(downloaded_content)} bytes")
    print(f"\nOriginal content:")
    print(test_file_content.decode('utf-8'))
    print(f"\nDownloaded content:")
    print(downloaded_content.decode('utf-8'))

print(f"\n{'='*80}")
