#!/usr/bin/env python3
"""
Simple test for token update function
"""
import sys
sys.path.insert(0, '/Users/ravi/Documents/personal/kite_utils_package')

def main():
    print("🧪 Testing Custom Token Update Function")
    print("=" * 50)
    
    try:
        # Import our custom function
        from kite_utils.auth import update_env_key
        
        # Test token
        test_token = "test_token_no_quotes_12345"
        print(f"📝 Test token: {test_token}")
        
        print("\n🔧 Updating .env file...")
        update_env_key('.env', 'ACCESS_TOKEN', test_token)
        update_env_key('.env', 'KITE_ACCESS_TOKEN', test_token)
        
        print("\n📄 Checking .env file results:")
        with open('.env', 'r') as f:
            for line_num, line in enumerate(f, 1):
                if 'ACCESS_TOKEN' in line and not line.strip().startswith('#'):
                    print(f"  Line {line_num}: {line.strip()}")
                    
                    # Check for quotes
                    token_part = line.split('=', 1)[1].strip() if '=' in line else ""
                    if token_part.startswith('"') and token_part.endswith('"'):
                        print(f"    ⚠️  Has quotes: {token_part}")
                    elif token_part.startswith("'") and token_part.endswith("'"):
                        print(f"    ⚠️  Has quotes: {token_part}")
                    else:
                        print(f"    ✅ Clean format: {token_part}")
        
        print(f"\n✅ Test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
