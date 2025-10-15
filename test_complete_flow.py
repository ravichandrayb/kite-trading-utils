#!/usr/bin/env python3
"""
Test the complete automated token generation flow
"""
import sys
sys.path.insert(0, '/Users/ravi/Documents/personal/kite_utils_package')

from kite_utils.auth import generate_access_token_automated

def main():
    print("🧪 Testing Complete Automated Token Generation Flow")
    print("=" * 60)
    
    try:
        # Test with our custom function
        result = generate_access_token_automated()
        
        if result:
            print(f"\n✅ Token generation successful!")
            print(f"Access Token: {result}")
            
            # Check .env file
            print(f"\n📄 Checking .env file contents:")
            with open('.env', 'r') as f:
                lines = f.readlines()
                for line in lines:
                    if 'ACCESS_TOKEN' in line or 'REFRESH_TOKEN' in line:
                        print(f"  {line.strip()}")
        else:
            print("❌ Token generation failed")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
