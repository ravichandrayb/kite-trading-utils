#!/usr/bin/env python3
"""
Test the automated token generation with real-looking scenarios
"""

import sys
sys.path.insert(0, '.')

import threading
import time
import urllib.request
from http.server import HTTPServer
from kite_utils.auth import TokenCaptureServer

def test_realistic_scenarios():
    """Test with realistic Zerodha-like URLs"""
    
    print("🎯 Realistic Zerodha URL Testing")
    print("=" * 50)
    
    test_cases = [
        {
            "name": "Successful Login",
            "token": "h06I6Ydv95y23D2Dp7lQ3Sjou2L6bphi",
            "url_params": "request_token=h06I6Ydv95y23D2Dp7lQ3Sjou2L6bphi&action=login&status=success"
        },
        {
            "name": "Login with User ID", 
            "token": "xyz789abc123def456ghi789jkl012mno",
            "url_params": "request_token=xyz789abc123def456ghi789jkl012mno&action=login&status=success&user_id=AB1234"
        },
        {
            "name": "Failed Login (No Token)",
            "token": None,
            "url_params": "action=login&status=error&message=Invalid+credentials"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 Test Case {i}: {test_case['name']}")
        print("-" * 40)
        
        # Reset token
        TokenCaptureServer.request_token = None
        
        # Start server
        port = 8084 + i
        
        try:
            server = HTTPServer(('localhost', port), TokenCaptureServer)
            server_thread = threading.Thread(target=server.serve_forever)
            server_thread.daemon = True
            server_thread.start()
            
            # Simulate Zerodha redirect
            test_url = f"http://localhost:{port}/?{test_case['url_params']}"
            print(f"🌐 Simulated Zerodha redirect: {test_url}")
            
            try:
                response = urllib.request.urlopen(test_url)
                print(f"📥 HTTP Response: {response.getcode()}")
            except urllib.error.HTTPError as e:
                print(f"📥 HTTP Response: {e.code} (Expected for error cases)")
            except Exception as e:
                print(f"❌ Request error: {e}")
            
            # Give time for server output to appear
            time.sleep(0.5)
            
            # Verify results
            captured_token = TokenCaptureServer.request_token
            expected_token = test_case['token']
            
            if expected_token:
                if captured_token == expected_token:
                    print(f"✅ SUCCESS: Token captured correctly")
                else:
                    print(f"❌ FAIL: Expected {expected_token}, got {captured_token}")
            else:
                if not captured_token:
                    print(f"✅ SUCCESS: No token captured (as expected)")
                else:
                    print(f"❌ FAIL: Unexpected token captured: {captured_token}")
            
            # Cleanup
            server.shutdown()
            server.server_close()
            
        except Exception as e:
            print(f"❌ Server error: {e}")
    
    print(f"\n🎉 All test cases completed!")

if __name__ == "__main__":
    test_realistic_scenarios()
