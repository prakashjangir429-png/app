#!/usr/bin/env python3
"""
YesMadam Beauty Services Backend API Testing
Tests all backend endpoints for the beauty booking app
"""

import requests
import json
import sys
import os
from datetime import datetime, timedelta

# Get backend URL from frontend .env file
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=', 1)[1].strip()
    except FileNotFoundError:
        print("❌ Frontend .env file not found")
        return None
    return None

BASE_URL = get_backend_url()
if not BASE_URL:
    print("❌ Could not get backend URL from frontend/.env")
    sys.exit(1)

API_BASE = f"{BASE_URL}/api"

print(f"🔗 Testing backend at: {API_BASE}")

# Test data
TEST_USER = {
    "name": "Priya Sharma",
    "email": "priya.sharma@example.com", 
    "phone": "+91-9876543210",
    "password": "SecurePass123!"
}

# Global variables to store test data
auth_token = None
user_id = None
service_id = None
booking_id = None

def print_test_result(test_name, success, message="", response_data=None):
    """Print formatted test results"""
    status = "✅" if success else "❌"
    print(f"{status} {test_name}")
    if message:
        print(f"   {message}")
    if response_data and not success:
        print(f"   Response: {response_data}")
    print()

def test_user_registration():
    """Test POST /api/auth/register"""
    global auth_token, user_id
    
    print("🧪 Testing User Registration...")
    
    try:
        response = requests.post(f"{API_BASE}/auth/register", json=TEST_USER, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if 'token' in data and 'user' in data:
                auth_token = data['token']
                user_id = data['user']['id']
                print_test_result(
                    "User Registration", 
                    True, 
                    f"User registered successfully. ID: {user_id}"
                )
                return True
            else:
                print_test_result(
                    "User Registration", 
                    False, 
                    "Missing token or user in response", 
                    data
                )
                return False
        else:
            print_test_result(
                "User Registration", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("User Registration", False, f"Request failed: {str(e)}")
        return False

def test_user_login():
    """Test POST /api/auth/login"""
    global auth_token, user_id
    
    print("🧪 Testing User Login...")
    
    login_data = {
        "email": TEST_USER["email"],
        "password": TEST_USER["password"]
    }
    
    try:
        response = requests.post(f"{API_BASE}/auth/login", json=login_data, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if 'token' in data and 'user' in data:
                auth_token = data['token']  # Update token from login
                user_id = data['user']['id']
                print_test_result(
                    "User Login", 
                    True, 
                    f"Login successful. User: {data['user']['name']}"
                )
                return True
            else:
                print_test_result(
                    "User Login", 
                    False, 
                    "Missing token or user in response", 
                    data
                )
                return False
        else:
            print_test_result(
                "User Login", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("User Login", False, f"Request failed: {str(e)}")
        return False

def test_services_listing():
    """Test GET /api/services"""
    global service_id
    
    print("🧪 Testing Services Listing...")
    
    try:
        response = requests.get(f"{API_BASE}/services", timeout=10)
        
        if response.status_code == 200:
            services = response.json()
            if isinstance(services, list) and len(services) > 0:
                service_id = services[0]['id']  # Store first service ID for booking test
                print_test_result(
                    "Services Listing", 
                    True, 
                    f"Found {len(services)} services. First service: {services[0]['name']}"
                )
                return True
            else:
                print_test_result(
                    "Services Listing", 
                    False, 
                    "No services found or invalid response format", 
                    services
                )
                return False
        else:
            print_test_result(
                "Services Listing", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("Services Listing", False, f"Request failed: {str(e)}")
        return False

def test_service_detail():
    """Test GET /api/services/{service_id}"""
    
    print("🧪 Testing Service Detail...")
    
    if not service_id:
        print_test_result("Service Detail", False, "No service ID available from previous test")
        return False
    
    try:
        response = requests.get(f"{API_BASE}/services/{service_id}", timeout=10)
        
        if response.status_code == 200:
            service = response.json()
            if 'id' in service and 'name' in service and 'price' in service:
                print_test_result(
                    "Service Detail", 
                    True, 
                    f"Service details: {service['name']} - ₹{service['price']}"
                )
                return True
            else:
                print_test_result(
                    "Service Detail", 
                    False, 
                    "Invalid service data structure", 
                    service
                )
                return False
        else:
            print_test_result(
                "Service Detail", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("Service Detail", False, f"Request failed: {str(e)}")
        return False

def test_booking_creation():
    """Test POST /api/bookings (requires auth)"""
    global booking_id
    
    print("🧪 Testing Booking Creation...")
    
    if not auth_token:
        print_test_result("Booking Creation", False, "No auth token available")
        return False
    
    if not service_id:
        print_test_result("Booking Creation", False, "No service ID available")
        return False
    
    # Create booking for tomorrow
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    booking_data = {
        "service_id": service_id,
        "user_id": user_id,
        "date": tomorrow,
        "time": "14:00",
        "address": "123 MG Road, Bangalore, Karnataka 560001",
        "notes": "Please call before arriving"
    }
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.post(f"{API_BASE}/bookings", json=booking_data, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if 'id' in data and 'message' in data:
                booking_id = data['id']
                print_test_result(
                    "Booking Creation", 
                    True, 
                    f"Booking created successfully. ID: {booking_id}"
                )
                return True
            else:
                print_test_result(
                    "Booking Creation", 
                    False, 
                    "Invalid booking response format", 
                    data
                )
                return False
        else:
            print_test_result(
                "Booking Creation", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("Booking Creation", False, f"Request failed: {str(e)}")
        return False

def test_user_bookings():
    """Test GET /api/bookings (requires auth)"""
    
    print("🧪 Testing User Bookings List...")
    
    if not auth_token:
        print_test_result("User Bookings", False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{API_BASE}/bookings", headers=headers, timeout=10)
        
        if response.status_code == 200:
            bookings = response.json()
            if isinstance(bookings, list):
                print_test_result(
                    "User Bookings", 
                    True, 
                    f"Retrieved {len(bookings)} bookings"
                )
                
                # Verify booking structure
                if len(bookings) > 0:
                    booking = bookings[0]
                    if 'service' in booking and 'date' in booking and 'status' in booking:
                        print(f"   Latest booking: {booking['service']['name']} on {booking['date']}")
                    else:
                        print("   ⚠️  Booking structure missing expected fields")
                
                return True
            else:
                print_test_result(
                    "User Bookings", 
                    False, 
                    "Invalid bookings response format", 
                    bookings
                )
                return False
        else:
            print_test_result(
                "User Bookings", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("User Bookings", False, f"Request failed: {str(e)}")
        return False

def test_user_profile():
    """Test GET /api/user/profile (requires auth)"""
    
    print("🧪 Testing User Profile...")
    
    if not auth_token:
        print_test_result("User Profile", False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    try:
        response = requests.get(f"{API_BASE}/user/profile", headers=headers, timeout=10)
        
        if response.status_code == 200:
            profile = response.json()
            if 'id' in profile and 'name' in profile and 'email' in profile:
                print_test_result(
                    "User Profile", 
                    True, 
                    f"Profile: {profile['name']} ({profile['email']})"
                )
                return True
            else:
                print_test_result(
                    "User Profile", 
                    False, 
                    "Invalid profile data structure", 
                    profile
                )
                return False
        else:
            print_test_result(
                "User Profile", 
                False, 
                f"HTTP {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("User Profile", False, f"Request failed: {str(e)}")
        return False

def test_authentication_failure():
    """Test API with invalid token"""
    
    print("🧪 Testing Authentication Failure...")
    
    headers = {"Authorization": "Bearer invalid_token"}
    
    try:
        response = requests.get(f"{API_BASE}/user/profile", headers=headers, timeout=10)
        
        if response.status_code == 401:
            print_test_result(
                "Authentication Failure", 
                True, 
                "Correctly rejected invalid token"
            )
            return True
        else:
            print_test_result(
                "Authentication Failure", 
                False, 
                f"Expected 401, got {response.status_code}: {response.text}"
            )
            return False
            
    except requests.exceptions.RequestException as e:
        print_test_result("Authentication Failure", False, f"Request failed: {str(e)}")
        return False

def main():
    """Run all backend tests"""
    print("🚀 Starting YesMadam Backend API Tests")
    print("=" * 50)
    
    test_results = []
    
    # Test sequence
    test_results.append(test_user_registration())
    test_results.append(test_user_login())
    test_results.append(test_services_listing())
    test_results.append(test_service_detail())
    test_results.append(test_booking_creation())
    test_results.append(test_user_bookings())
    test_results.append(test_user_profile())
    test_results.append(test_authentication_failure())
    
    # Summary
    print("=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    
    if passed == total:
        print("\n🎉 All backend tests passed! The YesMadam API is working correctly.")
        return True
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please check the issues above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)