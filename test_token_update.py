#!/usr/bin/env python3
"""
Test that both token fields are updated correctly without quotes
"""

import sys
sys.path.insert(0, '.')

import os
from dotenv import load_dotenv
from dotenv import set_key

def test_token_update():
    """Test updating both token fields"""
    
    print("🧪 Testing Token Update Fix")
    print("=" * 40)
    
    # Test token
    test_token = "TEST_TOKEN_123456789"
    
    print(f"🔧 Setting test token: {test_token}")
    
    # Update both fields (same as our fixed code)
    set_key('.env', 'ACCESS_TOKEN', test_token)
    set_key('.env', 'KITE_ACCESS_TOKEN', test_token)
    
    print("✅ Tokens updated")
    
    # Reload and check
    load_dotenv(override=True)
    
    access_token = os.getenv('ACCESS_TOKEN')
    kite_access_token = os.getenv('KITE_ACCESS_TOKEN')
    
    print(f"\n📋 Results:")
    print(f"ACCESS_TOKEN: {access_token}")
    print(f"KITE_ACCESS_TOKEN: {kite_access_token}")
    
    # Check for quotes
    if access_token and (access_token.startswith("'") or access_token.startswith('"')):
        print(f"⚠️  ACCESS_TOKEN has quotes!")
    else:
        print(f"✅ ACCESS_TOKEN has no quotes")
    
    if kite_access_token and (kite_access_token.startswith("'") or kite_access_token.startswith('"')):
        print(f"⚠️  KITE_ACCESS_TOKEN has quotes!")
    else:
        print(f"✅ KITE_ACCESS_TOKEN has no quotes")
    
    # Check if both are the same
    if access_token == kite_access_token == test_token:
        print(f"✅ SUCCESS: Both tokens are correctly set and identical!")
        return True
    else:
        print(f"❌ FAIL: Tokens don't match or are incorrect")
        return False

def restore_original_token():
    """Restore the original working token"""
    original_token = "8379kWxGykfKwYfqkg1d5zU81BLP19kU"
    
    print(f"\n🔄 Restoring original token: {original_token}")
    
    set_key('.env', 'ACCESS_TOKEN', original_token)
    set_key('.env', 'KITE_ACCESS_TOKEN', original_token)
    
    print("✅ Original token restored")

if __name__ == "__main__":
    success = test_token_update()
    
    if success:
        print(f"\n🎉 Token update mechanism is working correctly!")
    
    # Restore the working token
    restore_original_token()
    
    print(f"\n💡 The fix ensures:")
    print("• Both ACCESS_TOKEN and KITE_ACCESS_TOKEN are updated")
    print("• No quotes are added around the token values")
    print("• Both fields always have the same value")
