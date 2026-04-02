#!/usr/bin/env python3
"""
Debug script to check all routes and their accessibility
"""

from app import app

def debug_routes():
    print("Debugging Flask Routes")
    print("=" * 50)
    
    # Print all registered routes
    print("Registered Routes:")
    for rule in app.url_map.iter_rules():
        print(f"  {rule.rule} -> {rule.endpoint} [{', '.join(rule.methods)}]")
    
    print("\n" + "=" * 50)
    
    # Test each route
    print("Testing Route Accessibility:")
    
    with app.test_client() as client:
        routes_to_test = [
            '/',
            '/login',
            '/register',
            '/farmer_dashboard',
            '/consumer_dashboard',
            '/add_crop',
            '/add_consumer_request',
            '/view_matches',
            '/logout'
        ]
        
        for route in routes_to_test:
            try:
                response = client.get(route)
                status = "OK" if response.status_code == 200 else "FAIL"
                print(f"  {status} {route} -> {response.status_code}")
            except Exception as e:
                print(f"  ERROR {route} -> {e}")
    
    print("\n" + "=" * 50)
    print("Server Configuration:")
    print(f"  SERVER_NAME: {app.config.get('SERVER_NAME', 'Not set')}")
    print(f"  APPLICATION_ROOT: {app.config.get('APPLICATION_ROOT', 'Not set')}")
    print(f"  PREFERRED_URL_SCHEME: {app.config.get('PREFERRED_URL_SCHEME', 'Not set')}")
    print(f"  DEBUG: {app.config.get('DEBUG', 'Not set')}")
    
    print("\nTo start the application:")
    print("  python app.py")
    print("\nThen access:")
    print("  http://localhost:5000")

if __name__ == "__main__":
    debug_routes()
