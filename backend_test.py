#!/usr/bin/env python3
"""
Backend API Testing for Construction ERP
Tests all major API endpoints with demo credentials
"""

import requests
import sys
import json
from datetime import datetime

class ERPAPITester:
    def __init__(self, base_url="https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.company_id = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}")
                self.failed_tests.append({
                    'name': name,
                    'expected': expected_status,
                    'actual': response.status_code,
                    'response': response.text[:200]
                })
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append({
                'name': name,
                'error': str(e)
            })
            return False, {}

    def test_demo_login(self):
        """Test login with demo credentials"""
        success, response = self.run_test(
            "Demo Login",
            "POST",
            "auth/login",
            200,
            data={
                "company_code": "1234",
                "phone": "9876543210",
                "password": "password123"
            }
        )
        if success and 'token' in response:
            self.token = response['token']
            self.company_id = response.get('company', {}).get('id')
            self.user_id = response.get('user', {}).get('id')
            print(f"   Token obtained: {self.token[:20]}...")
            return True
        return False

    def test_auth_me(self):
        """Test get current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        return success

    def test_dashboard_stats(self):
        """Test dashboard stats endpoint"""
        success, response = self.run_test(
            "Dashboard Stats",
            "GET",
            "dashboard/stats",
            200
        )
        return success

    def test_sites_list(self):
        """Test sites listing"""
        success, response = self.run_test(
            "Sites List",
            "GET",
            "sites",
            200
        )
        return success

    def test_projects_list(self):
        """Test projects listing"""
        success, response = self.run_test(
            "Projects List",
            "GET",
            "projects",
            200
        )
        return success

    def test_challans_list(self):
        """Test challans listing"""
        success, response = self.run_test(
            "Challans List",
            "GET",
            "challans?limit=10",
            200
        )
        return success

    def test_bills_list(self):
        """Test bills listing"""
        success, response = self.run_test(
            "Bills List",
            "GET",
            "bills?limit=10",
            200
        )
        return success

    def test_payments_list(self):
        """Test payments listing"""
        success, response = self.run_test(
            "Payments List",
            "GET",
            "payments?limit=10",
            200
        )
        return success

    def test_users_list(self):
        """Test users listing"""
        success, response = self.run_test(
            "Users List",
            "GET",
            "users",
            200
        )
        return success

    def test_parties_list(self):
        """Test parties listing"""
        success, response = self.run_test(
            "Parties List",
            "GET",
            "parties",
            200
        )
        return success

    def test_checking_unchecked(self):
        """Test checking dashboard - unchecked entries"""
        success, response = self.run_test(
            "Unchecked Entries",
            "GET",
            "checking/unchecked",
            200
        )
        return success

def main():
    print("🚀 Starting Construction ERP Backend API Tests")
    print("=" * 60)
    
    tester = ERPAPITester()
    
    # Test authentication first
    if not tester.test_demo_login():
        print("\n❌ Demo login failed - cannot proceed with other tests")
        return 1
    
    # Test core endpoints
    test_functions = [
        tester.test_auth_me,
        tester.test_dashboard_stats,
        tester.test_sites_list,
        tester.test_projects_list,
        tester.test_challans_list,
        tester.test_bills_list,
        tester.test_payments_list,
        tester.test_users_list,
        tester.test_parties_list,
        tester.test_checking_unchecked
    ]
    
    for test_func in test_functions:
        test_func()
    
    # Print summary
    print("\n" + "=" * 60)
    print(f"📊 Test Summary:")
    print(f"   Total Tests: {tester.tests_run}")
    print(f"   Passed: {tester.tests_passed}")
    print(f"   Failed: {len(tester.failed_tests)}")
    print(f"   Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.failed_tests:
        print(f"\n❌ Failed Tests:")
        for test in tester.failed_tests:
            error_msg = test.get('error', f"Expected {test.get('expected')}, got {test.get('actual')}")
            print(f"   - {test['name']}: {error_msg}")
    
    return 0 if len(tester.failed_tests) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())