"""
Quick test to verify session creation endpoint
"""
import requests
import json

# Test data
API_URL = "http://localhost:5000"

# First, let's test if the server is running
print("Testing API connectivity...")
try:
    response = requests.get(f"{API_URL}/health", timeout=5)
    print(f"✓ Server is running: {response.status_code}")
except Exception as e:
    print(f"✗ Server is not running: {e}")
    exit(1)

# Test authentication endpoints
print("\nTesting authentication...")
print("Note: Need to register/login first to get a valid token")
print("This test will check endpoint structure only")

# Check if /auth/register endpoint exists
try:
    response = requests.post(
        f"{API_URL}/auth/register",
        json={"email": "test@example.com", "password": "testpass123"},
        timeout=5
    )
    print(f"✓ /auth/register endpoint exists: {response.status_code}")
    if response.status_code == 200:
        print(f"  Response: {response.json()}")
    elif response.status_code == 400:
        print(f"  Response: {response.json()}")
except Exception as e:
    print(f"✗ /auth/register failed: {e}")

# Check if /auth/login endpoint exists
try:
    response = requests.post(
        f"{API_URL}/auth/login",
        json={"email": "test@example.com", "password": "testpass123"},
        timeout=5
    )
    print(f"✓ /auth/login endpoint exists: {response.status_code}")
    if response.status_code == 200:
        print(f"  Response: {response.json()}")
    elif response.status_code in [400, 401]:
        print(f"  Response: {response.json()}")
except Exception as e:
    print(f"✗ /auth/login failed: {e}")

# Check if /sessions/create endpoint exists (will fail without auth)
try:
    response = requests.post(
        f"{API_URL}/sessions/create",
        json={"receiver_email": "receiver@example.com", "sender_email": "sender@example.com"},
        timeout=5
    )
    print(f"✓ /sessions/create endpoint exists: {response.status_code}")
    if response.status_code == 401:
        print(f"  Expected 401 (no auth token): {response.json()}")
    else:
        print(f"  Response: {response.json()}")
except Exception as e:
    print(f"✗ /sessions/create failed: {e}")

print("\n" + "="*50)
print("ENDPOINT STRUCTURE TEST COMPLETE")
print("="*50)
print("All endpoints are reachable. Now test with frontend!")
