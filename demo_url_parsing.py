#!/usr/bin/env python3
"""
Demonstration of URL parsing for request token extraction
"""

from urllib.parse import urlparse, parse_qs

def demonstrate_url_parsing():
    """Show how the URL parsing works step by step"""
    
    print("🔍 Request Token Extraction Demonstration")
    print("=" * 60)
    
    # Example URLs that Zerodha would redirect to
    example_urls = [
        "/?request_token=ABC123XYZ456&action=login&status=success",
        "/?request_token=DEF789GHI012&action=login&status=success&user_id=TEST123",
        "/?action=login&status=error&message=login_failed",  # Error case
    ]
    
    for i, url in enumerate(example_urls, 1):
        print(f"\n📋 Example {i}: {url}")
        print("-" * 50)
        
        # Step 1: Parse URL
        parsed_url = urlparse(url)
        print(f"🔧 URL Path: {parsed_url.path}")
        print(f"🔧 URL Query: {parsed_url.query}")
        
        # Step 2: Parse query parameters
        query_params = parse_qs(parsed_url.query)
        print(f"🔧 Query Params: {query_params}")
        
        # Step 3: Extract request token
        if 'request_token' in query_params:
            request_token = query_params['request_token'][0]
            print(f"✅ Request Token Found: {request_token}")
        else:
            print(f"❌ No Request Token Found")
            print(f"   Available keys: {list(query_params.keys())}")

def demonstrate_actual_capture():
    """Show what happens in the actual server"""
    print(f"\n🖥️  What Happens in TokenCaptureServer")
    print("=" * 50)
    
    # Simulate what the server receives
    simulated_path = "/?request_token=REAL_TOKEN_12345&action=login&status=success"
    
    print(f"📥 Server receives request for: {simulated_path}")
    
    # This is exactly what happens in do_GET method
    parsed_url = urlparse(simulated_path)
    query_params = parse_qs(parsed_url.query)
    
    print(f"🔍 Parsed query params: {query_params}")
    
    if 'request_token' in query_params:
        captured_token = query_params['request_token'][0]
        print(f"✅ Token captured: {captured_token}")
        print(f"💾 This gets stored in: TokenCaptureServer.request_token")
    else:
        print(f"❌ No token found in URL")

if __name__ == "__main__":
    demonstrate_url_parsing()
    demonstrate_actual_capture()
    
    print(f"\n🎯 Key Points:")
    print("• urlparse() breaks down the URL into components")
    print("• parse_qs() converts query string to dictionary") 
    print("• query_params['request_token'][0] gets the token value")
    print("• The token is stored in a class variable for later use")
    print("• Error handling checks if 'request_token' key exists")
