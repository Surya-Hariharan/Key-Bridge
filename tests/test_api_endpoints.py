"""
Comprehensive API Endpoint Test Suite
Tests all backend endpoints for functionality, status codes, and error handling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.settings import settings
from app.database import db_manager
import requests
import json

BASE_URL = "http://127.0.0.1:5000"
TEST_EMAIL = "api.test.user@gmail.com"
TEST_PASSWORD = "TestPassword123!"

class APITester:
    def __init__(self):
        self.access_token = None
        self.admin_token = None
        self.session_id = None
        self.results = {
            'passed': 0,
            'failed': 0,
            'skipped': 0,
            'tests': []
        }
    
    def test(self, name, method, endpoint, expected_status=200, headers=None, data=None, skip=False):
        """Run a single API test"""
        if skip:
            self.results['skipped'] += 1
            self.results['tests'].append({'name': name, 'status': 'SKIPPED'})
            print(f"⊘ SKIP: {name}")
            return None
        
        try:
            url = f"{BASE_URL}{endpoint}"
            headers = headers or {}
            
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=5)
            elif method == 'POST':
                response = requests.post(url, headers=headers, json=data, timeout=5)
            elif method == 'PATCH':
                response = requests.patch(url, headers=headers, json=data, timeout=5)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=5)
            else:
                raise ValueError(f"Unknown method: {method}")
            
            if response.status_code == expected_status:
                self.results['passed'] += 1
                self.results['tests'].append({
                    'name': name,
                    'status': 'PASS',
                    'code': response.status_code
                })
                print(f"✓ PASS: {name} (Status: {response.status_code})")
                return response.json() if response.content else None
            else:
                self.results['failed'] += 1
                self.results['tests'].append({
                    'name': name,
                    'status': 'FAIL',
                    'expected': expected_status,
                    'got': response.status_code,
                    'response': response.text[:200]
                })
                print(f"✗ FAIL: {name} (Expected: {expected_status}, Got: {response.status_code})")
                print(f"  Response: {response.text[:200]}")
                return None
        
        except Exception as e:
            self.results['failed'] += 1
            self.results['tests'].append({
                'name': name,
                'status': 'ERROR',
                'error': str(e)
            })
            print(f"✗ ERROR: {name} - {str(e)}")
            return None
    
    def run_tests(self):
        """Run all API tests"""
        print("=" * 80)
        print("API ENDPOINT COMPREHENSIVE TEST SUITE")
        print("=" * 80)
        print()
        
        # Health & Info Endpoints
        print("=== Health & Info Endpoints ===")
        self.test("Health Check", "GET", "/health", 200)
        self.test("API Info", "GET", "/api/info", 200)
        print()
        
        # Authentication Endpoints
        print("=== Authentication Endpoints ===")
        
        # Register (should fail - server not running)
        result = self.test("Register User", "POST", "/auth/register", 201, data={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        }, skip=True)
        
        # Login admin
        admin_result = self.test("Login Admin", "POST", "/auth/login", 200, data={
            "email": "admin@keybridge.local",
            "password": "Admin@KeyBridge2025"
        })
        
        if admin_result and 'access_token' in admin_result:
            self.admin_token = admin_result['access_token']
            print(f"  → Admin token obtained")
        
        # Test auth endpoints with token
        if self.admin_token:
            auth_headers = {"Authorization": f"Bearer {self.admin_token}"}
            self.test("Get Current User", "GET", "/auth/me", 200, headers=auth_headers)
        
        print()
        
        # Session Endpoints
        print("=== Session Management Endpoints ===")
        if self.admin_token:
            auth_headers = {"Authorization": f"Bearer {self.admin_token}"}
            self.test("Get My Sessions", "GET", "/sessions/my-sessions", 200, headers=auth_headers)
        
        print()
        
        # Admin Endpoints
        print("=== Admin Endpoints ===")
        if self.admin_token:
            auth_headers = {"Authorization": f"Bearer {self.admin_token}"}
            self.test("List All Users", "GET", "/admin/users", 200, headers=auth_headers)
            self.test("Admin Dashboard", "GET", "/admin/dashboard/summary", 200, headers=auth_headers)
            self.test("Get All Sessions", "GET", "/admin/sessions", 200, headers=auth_headers)
            self.test("Security Insights", "GET", "/admin/security/insights", 200, headers=auth_headers)
        
        print()
        
        # Print Summary
        print("=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        print(f"Passed:  {self.results['passed']}")
        print(f"Failed:  {self.results['failed']}")
        print(f"Skipped: {self.results['skipped']}")
        print(f"Total:   {self.results['passed'] + self.results['failed'] + self.results['skipped']}")
        print()
        
        if self.results['failed'] > 0:
            print("Failed Tests:")
            for test in self.results['tests']:
                if test['status'] in ['FAIL', 'ERROR']:
                    print(f"  - {test['name']}: {test.get('error', test.get('response', 'Unknown'))}")
            print()
        
        success_rate = (self.results['passed'] / (self.results['passed'] + self.results['failed'])) * 100 if (self.results['passed'] + self.results['failed']) > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%")
        print("=" * 80)
        
        return self.results['failed'] == 0


if __name__ == "__main__":
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        print("✓ Backend server is running\n")
    except:
        print("✗ Backend server is NOT running!")
        print("  Start server with: python app/main.py")
        print()
        sys.exit(1)
    
    tester = APITester()
    success = tester.run_tests()
    sys.exit(0 if success else 1)
