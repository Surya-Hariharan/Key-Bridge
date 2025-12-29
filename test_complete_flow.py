"""
Complete test: Create session with file -> Receiver accesses -> Receiver downloads
"""
import requests
import json
import time

BASE_URL = "http://localhost:5000"

print("=" * 70)
print("TESTING COMPLETE FILE UPLOAD AND DOWNLOAD FLOW")
print("=" * 70)

# Step 1: Login as sender
print("\n1️⃣ SENDER: Logging in...")
sender_login = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "yazhinisridharan2008@gmail.com",
    "password": "Yazh@2008"
})

if sender_login.status_code != 200:
    print(f"❌ Sender login failed: {sender_login.text}")
    exit(1)

sender_token = sender_login.json()['access_token']
print(f"✅ Sender logged in")

# Step 2: Create session with file
print("\n2️⃣ SENDER: Creating session with file...")
test_file_content = b"This is a test file!\nLine 2: Testing encryption\nLine 3: Hello receiver!"
test_file_name = "test_message.txt"

files = {'files': (test_file_name, test_file_content, 'text/plain')}
data = {
    'sender_email': 'yazhinisridharan2008@gmail.com',
    'receiver_email': 'lakshanrajagopal2008@gmail.com',
    'message': 'Testing file download',
    'approach': 'server',  # Server approach - key stored on server
    'expires_hours': '24'
}

create_response = requests.post(
    f"{BASE_URL}/sessions/create",
    headers={"Authorization": f"Bearer {sender_token}"},
    files=files,
    data=data
)

if create_response.status_code not in [200, 201]:
    print(f"❌ Session creation failed: {create_response.text}")
    exit(1)

session_data = create_response.json()
session_id = session_data['session']['session_id']
key_share = session_data['session']['key_share']
print(f"✅ Session created: {session_id}")
print(f"   Key share: {key_share}")
print(f"   File count: {session_data['session']['file_count']}")

# Step 3: Verify files are in database
print("\n3️⃣ SENDER: Checking files in session...")
files_response = requests.get(
    f"{BASE_URL}/sessions/{session_id}/files",
    headers={"Authorization": f"Bearer {sender_token}"}
)

if files_response.status_code != 200:
    print(f"❌ Failed to get files: {files_response.text}")
    exit(1)

files_data = files_response.json()
print(f"✅ Files in session: {files_data['total_files']}")
for file in files_data['files']:
    print(f"   - {file['filename']} ({file['file_size']} bytes)")

if files_data['total_files'] == 0:
    print("❌ NO FILES FOUND! File encryption failed!")
    exit(1)

file_id = files_data['files'][0]['file_id']
print(f"   File ID: {file_id}")

# Step 4: Login as receiver
print("\n4️⃣ RECEIVER: Logging in...")
receiver_login = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "lakshanrajagopal2008@gmail.com",
    "password": "Laksh@2008"
})

if receiver_login.status_code != 200:
    print(f"❌ Receiver login failed: {receiver_login.text}")
    exit(1)

receiver_token = receiver_login.json()['access_token']
print(f"✅ Receiver logged in")

# Step 5: Receiver gets session files
print("\n5️⃣ RECEIVER: Getting session files...")
receiver_files_response = requests.get(
    f"{BASE_URL}/sessions/{session_id}/files",
    headers={"Authorization": f"Bearer {receiver_token}"}
)

if receiver_files_response.status_code != 200:
    print(f"❌ Receiver can't access files: {receiver_files_response.text}")
    exit(1)

receiver_files = receiver_files_response.json()
print(f"✅ Receiver sees {receiver_files['total_files']} file(s)")

# Step 6: Receiver requests access with key_share
print("\n6️⃣ RECEIVER: Requesting file access with key share...")
access_response = requests.post(
    f"{BASE_URL}/sessions/{session_id}/access",
    headers={"Authorization": f"Bearer {receiver_token}"},
    json={
        "client_key_half": key_share,
        "file_id": file_id
    }
)

if access_response.status_code != 200:
    print(f"❌ Access denied: {access_response.text}")
    print(f"   Status code: {access_response.status_code}")
    exit(1)

access_data = access_response.json()
print(f"✅ Access granted!")
print(f"   Filename: {access_data['filename']}")
print(f"   File size: {access_data['file_size']} bytes")

# Step 7: Receiver downloads file
print("\n7️⃣ RECEIVER: Downloading file...")
download_response = requests.get(
    f"{BASE_URL}/sessions/{session_id}/download/{file_id}",
    headers={"Authorization": f"Bearer {receiver_token}"}
)

if download_response.status_code != 200:
    print(f"❌ Download failed: {download_response.text}")
    print(f"   Status code: {download_response.status_code}")
    exit(1)

downloaded_content = download_response.content
print(f"✅ File downloaded! Size: {len(downloaded_content)} bytes")

# Step 8: Verify content
print("\n8️⃣ VERIFICATION: Checking file content...")
if downloaded_content == test_file_content:
    print(f"✅ SUCCESS! File content matches original!")
    print(f"\nOriginal content:")
    print(test_file_content.decode('utf-8'))
    print(f"\nDownloaded content:")
    print(downloaded_content.decode('utf-8'))
else:
    print(f"❌ FAILED! Content mismatch!")
    print(f"Expected: {test_file_content}")
    print(f"Got: {downloaded_content}")

print("\n" + "=" * 70)
print("TEST COMPLETE")
print("=" * 70)
