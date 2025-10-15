#!/usr/bin/env python3
"""
Debug script to check Kite login URL and test server reception
"""

import sys
sys.path.insert(0, '.')

import os
from dotenv import load_dotenv
from kiteconnect import KiteConnect

load_dotenv()

def debug_kite_setup():
    """Debug the Kite login URL configuration"""
    
    print("🔍 Kite Login URL Debug")
    print("=" * 50)
    
    api_key = os.getenv('KITE_API_KEY')
    api_secret = os.getenv('KITE_API_SECRET')
    
    print(f"API Key: {api_key}")
    print(f"API Secret: {'*' * len(api_secret) if api_secret else 'None'}")
    
    if not api_key or not api_secret:
        print("❌ API credentials not found!")
        return
    
    # Create KiteConnect instance
    kite = KiteConnect(api_key=api_key)
    
    # Get login URL
    login_url = kite.login_url()
    print(f"\n🌐 Generated Login URL:")
    print(f"{login_url}")
    
    # Parse the login URL to understand its components
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(login_url)
    query_params = parse_qs(parsed.query)
    
    print(f"\n🔍 Login URL Components:")
    print(f"Base URL: {parsed.scheme}://{parsed.netloc}{parsed.path}")
    print(f"Query Parameters:")
    for key, value in query_params.items():
        print(f"  {key}: {value[0] if isinstance(value, list) else value}")
    
    # Check if redirect_uri is set
    redirect_uri = query_params.get('redirect_params', ['Not set'])[0]
    print(f"\n🔗 Redirect URI Configuration:")
    print(f"Current: {redirect_uri}")
    
    if redirect_uri == 'Not set' or 'localhost' not in redirect_uri:
        print(f"\n⚠️  POTENTIAL ISSUE:")
        print(f"The redirect URI might not be configured for localhost")
        print(f"Zerodha might redirect to a different URL than localhost:8080")
        print(f"\n💡 Suggestions:")
        print(f"1. Check your Kite app settings at https://kite.trade/connect/")
        print(f"2. Ensure redirect URL is set to: http://localhost:8080/")
        print(f"3. Or try different ports: 3000, 8000, etc.")
    
    print(f"\n📋 What to expect:")
    print(f"After login, Zerodha should redirect to:")
    print(f"http://localhost:8080/?request_token=YOUR_TOKEN&action=login&status=success")

if __name__ == "__main__":
    debug_kite_setup()
