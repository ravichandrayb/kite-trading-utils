#!/usr/bin/env python3
"""
Test with the real Kite callback URL format
"""

import sys
sys.path.insert(0, '.')

import threading
import time
import urllib.request
from http.server import HTTPServer
from kite_utils.auth import TokenCaptureServer

def test_real_kite_format():
    """Test with the exact URL format from Kite"""
    
    print("🎯 Testing Real Kite Callback Format")
    print("=" * 50)
    
    # Reset token
    TokenCaptureServer.request_token = None
    
    # Start server on port 8000 (matching Kite config)
    port = 8000
    server = HTTPServer(('localhost', port), TokenCaptureServer)
    
    # Start server in background
    server_thread = threading.Thread(target=server.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    print(f"✅ Server started on port {port}")
    
    # Test with your real URL format
    real_token = "NgfOxrMBi4G16GtOZClghpyFDHt3QmZB"
    test_url = f"http://localhost:{port}/callback?action=login&type=login&status=success&request_token={real_token}"
    
    print(f"\n🔗 Testing with real Kite URL format:")
    print(f"{test_url}")
    
    try:
        response = urllib.request.urlopen(test_url)
        print(f"\n📥 Response status: {response.getcode()}")
        time.sleep(1)  # Give time for server output
        
        # Check results
        if TokenCaptureServer.request_token == real_token:
            print(f"✅ SUCCESS: Token captured correctly!")
            print(f"Captured: {TokenCaptureServer.request_token}")
        else:
            print(f"❌ FAIL: Token not captured properly")
            print(f"Expected: {real_token}")
            print(f"Got: {TokenCaptureServer.request_token}")
            
    except Exception as e:
        print(f"❌ Request error: {e}")
    
    # Cleanup
    server.shutdown()
    server.server_close()
    print(f"\n✅ Test completed!")

if __name__ == "__main__":
    test_real_kite_format()
