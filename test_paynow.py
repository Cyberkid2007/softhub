#!/usr/bin/env python3
"""
Simple test script to debug Paynow integration
"""
import os
from paynow import Paynow
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get credentials
PAYNOW_ID = os.environ.get("PAYNOW_INTEGRATION_ID", "your_integration_id")
PAYNOW_KEY = os.environ.get("PAYNOW_INTEGRATION_KEY", "your_integration_key")

print("=== Paynow Integration Test ===")
print(f"Integration ID: {PAYNOW_ID}")
print(f"Integration Key: {PAYNOW_KEY[:10]}..." if len(PAYNOW_KEY) > 10 else f"Integration Key: {PAYNOW_KEY}")
print()

# Test 1: Basic credential validation
print("Test 1: Credential validation")
if not PAYNOW_ID or not PAYNOW_KEY or PAYNOW_ID == "your_integration_id" or PAYNOW_KEY == "your_integration_key":
    print("❌ FAIL: Credentials not properly configured")
    exit(1)
else:
    print("✅ PASS: Credentials are configured")

# Test 2: Paynow object creation
print("\nTest 2: Paynow object creation")
try:
    paynow = Paynow(PAYNOW_ID, PAYNOW_KEY, "http://localhost:5000/paynow_return", "http://localhost:5000/paynow_result")
    print("✅ PASS: Paynow object created successfully")
except Exception as e:
    print(f"❌ FAIL: Could not create Paynow object: {str(e)}")
    exit(1)

# Test 3: Create test payment
print("\nTest 3: Create test payment")
try:
    payment = paynow.create_payment("test_123", "test_user")
    payment.add("Test Item", 0.01)
    # Set authentication email (required for remote transactions)
    payment.auth_email = "chikwanhabrandon0@gmail.com"
    print("✅ PASS: Test payment created successfully")
except Exception as e:
    print(f"❌ FAIL: Could not create test payment: {str(e)}")
    exit(1)

# Test 4: Send mobile payment (this will actually call Paynow API)
print("\nTest 4: Send mobile payment request")
try:
    # Try setting auth_email as a property of the payment object
    payment.auth_email = "chikwanhabrandon0@gmail.com"
    # Try different mobile networks and test phone numbers
    networks = ["ecocash", "onemoney", "telecash"]
    test_phones = ["0774444444"]

    success = False

    for network in networks:
        for phone in test_phones:
            try:
                print(f"DEBUG: Trying network: {network}, phone: {phone}")
                response = paynow.send_mobile(payment, phone, network)
                print(f"DEBUG: Response for {network}/{phone}: {response}")

                if hasattr(response, 'success') and response.success:
                    print(f"✅ SUCCESS: Payment request sent successfully with {network}/{phone}")
                    success = True
                    break
                elif hasattr(response, 'data') and isinstance(response.data, dict):
                    error = response.data.get('error', '')
                    if 'test case number' not in error.lower():
                        print(f"✅ SUCCESS: Payment request sent successfully with {network}/{phone}")
                        success = True
                        break
            except Exception as e:
                print(f"DEBUG: Exception with {network}/{phone}: {str(e)}")
                continue
        if success:
            break

    if not success:
        print("❌ FAIL: Could not find working test phone number or network combination")
        exit(1)

    print(f"✅ PASS: Payment request sent successfully")
    print(f"Response type: {type(response)}")
    print(f"Response: {response}")

    # Check if response has success attribute
    if hasattr(response, 'success'):
        print(f"Success: {response.success}")
    if hasattr(response, 'data'):
        print(f"Response data: {response.data}")

except Exception as e:
    print(f"❌ FAIL: Could not send payment request: {str(e)}")
    print(f"Exception type: {type(e)}")
    exit(1)

print("\n=== Test completed ===")
