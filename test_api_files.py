"""Test if /sessions/<id>/files endpoint works"""
import requests

# Use the session ID from the previous test
session_id = "ab4260dc-089c-4b83-87c0-84d53d97f957"

# Login
login_url = "http://localhost:5000/auth/login"
login_data = {
    "email": "yazhinisridharan2008@gmail.com",
    "password": "Yazh@2008"
}

response = requests.post(login_url, json=login_data)
if response.status_code != 200:
    print(f"Login failed: {response.text}")
    exit(1)
token = response.json()['access_token']

# Get files from API
files_url = f"http://localhost:5000/sessions/{session_id}/files"
headers = {"Authorization": f"Bearer {token}"}

print(f"📥 Fetching files for session {session_id}...")
response = requests.get(files_url, headers=headers)

if response.status_code == 200:
    data = response.json()
    print(f"✅ API returned {data['total_files']} file(s)")
    for file in data['files']:
        print(f"  - {file['filename']} ({file['file_size']} bytes, {file['content_type']})")
else:
    print(f"❌ API error: {response.status_code}")
    print(response.text)
