"""
URL utilities for extracting request tokens from Kite redirect URLs

This module provides functions to:
- Extract request_token from full URLs
- Parse and validate Kite redirect URLs
- Monitor clipboard for URLs (optional)
"""

import re
from urllib.parse import urlparse, parse_qs


def extract_token_from_url(url):
    """
    Extract request_token from a Kite redirect URL
    
    Accepts various URL formats:
    - Full URL: http://127.0.0.1/?request_token=ABC123&action=login&status=success
    - Full URL: http://localhost:8000/callback?request_token=ABC123&action=login&status=success
    - Just the query string: ?request_token=ABC123&action=login&status=success
    - Just the token: ABC123
    
    Args:
        url (str): The URL or token string to parse
        
    Returns:
        str: The extracted request token, or None if not found
    """
    if not url:
        return None
    
    url = url.strip()
    
    # If it looks like just a token (no special characters except alphanumeric)
    if re.match(r'^[a-zA-Z0-9]+$', url) and len(url) >= 10:
        return url
    
    # Try to parse as URL
    try:
        # Add scheme if missing for proper parsing
        if not url.startswith(('http://', 'https://', '?')):
            url = 'http://dummy.com/' + url
        elif url.startswith('?'):
            url = 'http://dummy.com/' + url
            
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        
        if 'request_token' in query_params:
            return query_params['request_token'][0]
            
    except Exception:
        pass
    
    # Try regex extraction as fallback
    match = re.search(r'request_token=([a-zA-Z0-9]+)', url)
    if match:
        return match.group(1)
    
    return None


def validate_kite_url(url):
    """
    Validate if a URL is a valid Kite redirect URL
    
    Args:
        url (str): The URL to validate
        
    Returns:
        dict: Validation result with 'valid', 'token', 'status', 'action' keys
    """
    result = {
        'valid': False,
        'token': None,
        'status': None,
        'action': None,
        'error': None
    }
    
    if not url:
        result['error'] = 'Empty URL'
        return result
    
    try:
        # Handle URLs without scheme
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
            
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        
        # Extract parameters
        result['token'] = query_params.get('request_token', [None])[0]
        result['status'] = query_params.get('status', [None])[0]
        result['action'] = query_params.get('action', [None])[0]
        
        # Validate
        if result['token']:
            if result['status'] == 'success':
                result['valid'] = True
            else:
                result['error'] = f"Login status: {result['status']}"
        else:
            result['error'] = 'No request_token found in URL'
            
    except Exception as e:
        result['error'] = str(e)
    
    return result


def get_token_interactive():
    """
    Interactive function to get request token from user
    
    Accepts either:
    - Full redirect URL
    - Just the request token
    
    Returns:
        str: The extracted request token, or None if cancelled
    """
    print("\n🔧 REQUEST TOKEN EXTRACTION")
    print("=" * 50)
    print("You can paste either:")
    print("  • The FULL redirect URL")
    print("  • Just the request_token value")
    print("\nExample URL:")
    print("  http://127.0.0.1/?request_token=ABC123XYZ&action=login&status=success")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("\n📋 Paste URL or token: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n⏹️  Cancelled")
            return None
        
        if not user_input:
            print("❌ Input cannot be empty. Try again or press Ctrl+C to cancel.")
            continue
        
        # Try to extract token
        token = extract_token_from_url(user_input)
        
        if token:
            print(f"✅ Token extracted: {token}")
            
            # Validate if full URL was provided
            if 'request_token=' in user_input:
                validation = validate_kite_url(user_input)
                if validation['status'] and validation['status'] != 'success':
                    print(f"⚠️  Warning: Login status was '{validation['status']}'")
            
            return token
        else:
            print("❌ Could not extract request_token from input.")
            print("   Make sure you copied the complete URL or token.")
            continue


def try_clipboard_token():
    """
    Try to get request token from clipboard
    
    Returns:
        str: The extracted request token, or None if not found/available
    """
    try:
        import subprocess
        
        # macOS clipboard
        result = subprocess.run(['pbpaste'], capture_output=True, text=True, timeout=2)
        clipboard_content = result.stdout.strip()
        
        if clipboard_content:
            token = extract_token_from_url(clipboard_content)
            if token:
                return token
                
    except Exception:
        pass
    
    return None


def monitor_clipboard_for_token(timeout=300, check_interval=1):
    """
    Monitor clipboard for a Kite redirect URL containing request_token
    
    Args:
        timeout (int): Maximum time to wait in seconds (default: 5 minutes)
        check_interval (float): How often to check clipboard in seconds
        
    Returns:
        str: The extracted request token, or None if timeout
    """
    import time
    import subprocess
    
    print(f"\n👀 Monitoring clipboard for request token...")
    print(f"   Timeout: {timeout}s | Checking every {check_interval}s")
    print(f"   Copy the redirect URL and it will be detected automatically!")
    print("-" * 50)
    
    start_time = time.time()
    last_clipboard = ""
    
    try:
        while time.time() - start_time < timeout:
            try:
                # Get clipboard content (macOS)
                result = subprocess.run(['pbpaste'], capture_output=True, text=True, timeout=2)
                current_clipboard = result.stdout.strip()
                
                # Check if clipboard changed and contains request_token
                if current_clipboard != last_clipboard:
                    last_clipboard = current_clipboard
                    
                    if 'request_token=' in current_clipboard:
                        token = extract_token_from_url(current_clipboard)
                        if token:
                            print(f"\n✅ Token detected in clipboard!")
                            print(f"   Token: {token}")
                            return token
                            
            except subprocess.TimeoutExpired:
                pass
            except Exception as e:
                print(f"⚠️  Clipboard error: {e}")
                
            time.sleep(check_interval)
            
            # Progress indicator
            elapsed = int(time.time() - start_time)
            if elapsed % 30 == 0 and elapsed > 0:
                print(f"⏳ Still monitoring... ({elapsed}s elapsed)")
                
    except KeyboardInterrupt:
        print("\n⏹️  Monitoring cancelled")
        return None
    
    print(f"\n⏰ Timeout reached ({timeout}s)")
    return None


# Demo/test function
if __name__ == "__main__":
    print("🔧 URL Utils Demo")
    print("=" * 60)
    
    # Test URLs
    test_urls = [
        "http://127.0.0.1/?request_token=ABC123XYZ456&action=login&status=success",
        "http://localhost:8000/callback?request_token=DEF789&action=login&status=success",
        "?request_token=GHI012JKL&action=login&status=success",
        "request_token=MNO345PQR&action=login",
        "XYZ789ABC123DEF456",  # Just the token
        "invalid_url_without_token",
    ]
    
    print("\n📋 Testing extract_token_from_url():")
    print("-" * 40)
    for url in test_urls:
        token = extract_token_from_url(url)
        status = "✅" if token else "❌"
        print(f"{status} Input: {url[:50]}...")
        print(f"   Token: {token}")
        print()
    
    # Interactive mode
    print("\n" + "=" * 60)
    response = input("Try interactive mode? (y/n): ").strip().lower()
    if response == 'y':
        token = get_token_interactive()
        if token:
            print(f"\n🎉 Final token: {token}")
