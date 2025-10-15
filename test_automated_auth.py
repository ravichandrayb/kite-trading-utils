#!/usr/bin/env python3
"""
Test script for automated token generation
"""

from kite_utils import generate_access_token_automated
from dotenv import load_dotenv
import os

def main():
    # Load environment variables
    load_dotenv()
    
    print("🔑 Testing Automated Zerodha Token Generation")
    print("=" * 60)
    
    # Check if API credentials are set
    api_key = os.getenv('KITE_API_KEY')
    api_secret = os.getenv('KITE_API_SECRET')
    
    if not api_key or not api_secret:
        print("❌ Missing API credentials!")
        print("Please set KITE_API_KEY and KITE_API_SECRET in your .env file")
        return
    
    print(f"✅ API Key found: {api_key}")
    print(f"✅ API Secret found: {'*' * len(api_secret)}")
    
    print("\n🚀 Starting automated token generation...")
    print("This will:")
    print("1. Start a local HTTP server on localhost:8080")
    print("2. Open your browser for Zerodha login")
    print("3. Automatically capture the request token")
    print("4. Generate access and refresh tokens")
    print("5. Save tokens to your .env file")
    
    input("\nPress Enter to continue or Ctrl+C to cancel...")
    
    try:
        # Generate tokens automatically
        access_token, refresh_token = generate_access_token_automated()
        
        if access_token and refresh_token:
            print(f"\n🎉 SUCCESS! Tokens generated automatically!")
            print(f"✅ Access Token: {access_token[:20]}...")
            print(f"✅ Refresh Token: {refresh_token[:20]}...")
            print(f"✅ Tokens saved to .env file")
            
            print(f"\n🧪 Testing token validity...")
            from kite_utils import validate_token
            
            if validate_token(access_token):
                print(f"✅ Token is valid and working!")
            else:
                print(f"❌ Token validation failed")
                
        else:
            print(f"\n❌ Failed to generate tokens")
            
    except KeyboardInterrupt:
        print(f"\n\n⏹️  Operation cancelled by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()
