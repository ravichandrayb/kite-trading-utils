#!/usr/bin/env python3
"""
Quick test to verify the automated token generation is working
"""

import sys
sys.path.insert(0, '.')

from kite_utils import validate_token
import os
from dotenv import load_dotenv

load_dotenv()

def quick_validation_test():
    """Quick test to validate the current token"""
    
    print("🔍 Quick Token Validation Test")
    print("=" * 40)
    
    access_token = os.getenv('KITE_ACCESS_TOKEN', '').strip("'\"")
    
    if not access_token:
        print("❌ No access token found in .env file")
        return False
    
    print(f"🔑 Testing token: {access_token[:20]}...")
    
    if validate_token(access_token):
        print(f"✅ SUCCESS! Token is valid and working!")
        print(f"🎉 Automated token generation is working perfectly!")
        return True
    else:
        print(f"❌ Token validation failed")
        return False

if __name__ == "__main__":
    success = quick_validation_test()
    
    if success:
        print(f"\n🚀 Ready to use! You can now:")
        print("• Use kite_utils in your trading scripts")
        print("• Fetch historical data")
        print("• Access all Kite API features")
        print(f"\nExample usage:")
        print("from kite_utils import KiteDataFetcher")
        print("fetcher = KiteDataFetcher()")
        print("data = fetcher.fetch_historical_data('NIFTY50', days=30)")
    else:
        print(f"\n💡 Try running the automated token generation again:")
        print("python simple_test.py")
