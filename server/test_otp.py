"""
Temporary script to test OTP functionality
"""
import requests
import time

def test_auth_flow():
    print('=== Testing Authentication Flow ===')
    
    # Step 1: Send OTP
    print('1. Sending registration OTP...')
    response = requests.post('http://localhost:5000/api/auth/send-register-otp', 
                           json={'name': 'Test User', 'email': 'test@medbotpro.com'})
    print(f'OTP Send Status: {response.status_code}')
    
    # Step 2: Create a test endpoint to get OTP (temporary for testing)
    print('2. Testing registration with a mock OTP...')
    
    # For now, let's test the login flow instead
    print('\\n=== Testing Login Flow ===')
    
    # First, let's create a user directly in the database
    print('Creating test user directly...')
    
    # Test login OTP
    response = requests.post('http://localhost:5000/api/auth/send-login-otp',
                           json={'email': 'test@medbotpro.com'})
    print(f'Login OTP Send Status: {response.status_code}')
    
    print('\\n=== Test Complete ===')

if __name__ == '__main__':
    test_auth_flow()
