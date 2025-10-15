#!/usr/bin/env python3
"""
Simple test to verify URL debugging output
"""

import sys
sys.path.insert(0, '.')

import threading
import time
import urllib.request
from http.server import HTTPServer
from kite_utils.auth import TokenCaptureServer

def simple_url_test():
    print("🔍 Simple URL Debugging Test")
    print("=" * 40)
    
    # Reset token
    TokenCaptureServer.request_token = None
    
    # Start server
    port = 8083
    print(f"Starting server on port {port}...")
    
    try:
        server = HTTPServer(('localhost', port), TokenCaptureServer)
        
        # Start server in background
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.daemon = True
        server_thread.start()
        
        print(f"✅ Server started")
        
        # Give server time to start
        time.sleep(0.5)
        
        # Test URL with token
        test_url = f"http://localhost:{port}/?request_token=TEST123&action=login&status=success"
        print(f"\n🔗 Testing with URL: {test_url}")
        
        try:
            response = urllib.request.urlopen(test_url)
            print(f"Response status: {response.getcode()}")
            time.sleep(1)  # Give time for server output
        except Exception as e:
            print(f"Request error: {e}")
        
        # Check if token was captured
        print(f"\nCaptured token: {TokenCaptureServer.request_token}")
        
        # Shutdown
        server.shutdown()
        server.server_close()
        print("✅ Test completed")
        
    except Exception as e:
        print(f"❌ Server error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    simple_url_test()
