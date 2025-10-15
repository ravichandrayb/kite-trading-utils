#!/usr/bin/env python3
"""
Test the enhanced URL debugging functionality
"""

import sys
sys.path.insert(0, '.')

import threading
import time
from kite_utils.auth import TokenCaptureServer
from http.server import HTTPServer
import urllib.request

def test_enhanced_debugging():
    """Test the enhanced URL debugging output"""
    
    print("🧪 Testing Enhanced URL Debugging")
    print("=" * 50)
    
    # Reset the captured token
    TokenCaptureServer.request_token = None
    
    # Start server
    port = 8082
    server = HTTPServer(('localhost', port), TokenCaptureServer)
    
    # Start server in background thread
    server_thread = threading.Thread(target=server.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    print(f"✅ Server started on http://localhost:{port}")
    
    # Test case 1: Successful token capture
    print(f"\n📋 Test Case 1: Successful Token Capture")
    print("-" * 40)
    
    test_token = "REAL_TOKEN_ABC123XYZ456"
    success_url = f"http://localhost:{port}/?request_token={test_token}&action=login&status=success"
    
    print(f"🔗 Making request to: {success_url}")
    
    try:
        with urllib.request.urlopen(success_url) as response:
            print(f"📥 Server response status: {response.status}")
            time.sleep(0.5)  # Give time for prints to appear
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test case 2: Error case (no token)
    print(f"\n📋 Test Case 2: Error Case (No Token)")
    print("-" * 40)
    
    error_url = f"http://localhost:{port}/?action=login&status=error&message=login_failed"
    
    print(f"🔗 Making request to: {error_url}")
    
    try:
        with urllib.request.urlopen(error_url) as response:
            print(f"📥 Server response status: {response.status}")
            time.sleep(0.5)  # Give time for prints to appear
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test case 3: Complex URL with multiple parameters
    print(f"\n📋 Test Case 3: Complex URL with Multiple Parameters")
    print("-" * 40)
    
    complex_token = "COMPLEX_TOKEN_789GHI012"
    complex_url = f"http://localhost:{port}/?request_token={complex_token}&action=login&status=success&user_id=TEST123&broker=ZERODHA"
    
    print(f"🔗 Making request to: {complex_url}")
    
    try:
        with urllib.request.urlopen(complex_url) as response:
            print(f"📥 Server response status: {response.status}")
            time.sleep(0.5)  # Give time for prints to appear
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Shutdown server
    server.shutdown()
    server.server_close()
    
    print(f"\n🎯 Final Results:")
    print(f"Last captured token: {TokenCaptureServer.request_token}")
    print(f"\n✅ Enhanced debugging test completed!")

if __name__ == "__main__":
    test_enhanced_debugging()
    
    print(f"\n📝 What you'll see during real usage:")
    print("🔗 Received redirect URL: /?request_token=YOUR_ACTUAL_TOKEN&action=login&status=success")
    print("🔍 Query parameters found: {'request_token': ['YOUR_ACTUAL_TOKEN'], 'action': ['login'], 'status': ['success']}")
    print("✅ Request token extracted: YOUR_ACTUAL_TOKEN")
