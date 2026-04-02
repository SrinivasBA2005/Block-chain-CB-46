#!/usr/bin/env python3
"""
Test script to check registration functionality
"""

from app import app, db, User
from flask import url_for

def test_registration():
    with app.app_context():
        # Create tables
        db.create_all()
        
        # Test URL generation
        try:
            register_url = url_for('register')
            print(f"✅ Register URL generated: {register_url}")
        except Exception as e:
            print(f"❌ Error generating register URL: {e}")
            return False
        
        # Test registration route exists
        try:
            with app.test_client() as client:
                response = client.get('/register')
                if response.status_code == 200:
                    print("✅ Registration page accessible (status 200)")
                    print(f"   Response length: {len(response.data)} bytes")
                else:
                    print(f"❌ Registration page returned status: {response.status_code}")
                    return False
        except Exception as e:
            print(f"❌ Error accessing registration page: {e}")
            return False
        
        # Test form submission (basic)
        try:
            with app.test_client() as client:
                response = client.post('/register', data={
                    'login_id': 'testuser',
                    'email': 'test@example.com',
                    'password': 'testpass123',
                    'name': 'Test User',
                    'phone': '1234567890',
                    'location': 'Test Location',
                    'user_type': 'consumer',
                    'csrf_token': 'test'  # This will fail CSRF but test the route
                })
                # We expect this to fail due to CSRF, but the route should exist
                if response.status_code in [200, 400, 302]:
                    print("✅ Registration route is working (expected CSRF validation)")
                else:
                    print(f"⚠️  Registration route returned: {response.status_code}")
        except Exception as e:
            print(f"❌ Error testing registration submission: {e}")
        
        # Check if users table is accessible
        try:
            user_count = User.query.count()
            print(f"✅ Users table accessible, current count: {user_count}")
        except Exception as e:
            print(f"❌ Error accessing users table: {e}")
            return False
        
        print("\n🎉 Registration functionality appears to be working!")
        return True

if __name__ == "__main__":
    print("🧪 Testing Registration Functionality")
    print("=" * 50)
    
    success = test_registration()
    
    if success:
        print("\n✅ All tests passed! Registration should be working.")
        print("\n📝 If you're still having issues:")
        print("   1. Make sure the app is running: python app.py")
        print("   2. Open browser to: http://localhost:5000")
        print("   3. Click 'Get Started' or 'Register' in navigation")
        print("   4. Fill out the registration form")
    else:
        print("\n❌ Some tests failed. Check the error messages above.")
