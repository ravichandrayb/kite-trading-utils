"""
Authentication utilities for Kite API

This module provides comprehensive authentication functions including:
- Token generation and validation
- Interactive token generation
- Token status checking
- Session management
"""

import os
import json
import logging
import webbrowser
import threading
import time
import requests
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from kiteconnect import KiteConnect
from dotenv import load_dotenv, set_key

load_dotenv()
logger = logging.getLogger(__name__)


def update_env_key(env_file, key, value):
    """Update environment variable without adding quotes"""
    import re
    
    try:
        # Read the current file
        with open(env_file, 'r') as f:
            content = f.read()
        
        # Pattern to match the key (with or without quotes)
        pattern = rf'^{re.escape(key)}\s*=.*$'
        new_line = f'{key}={value}'
        
        # Replace existing key or add new one
        if re.search(pattern, content, re.MULTILINE):
            content = re.sub(pattern, new_line, content, flags=re.MULTILINE)
        else:
            # Add new key at the end
            content += f'\n{new_line}\n'
        
        # Write back to file
        with open(env_file, 'w') as f:
            f.write(content)
            
        logger.info(f"Updated {key} in {env_file}")
        
    except Exception as e:
        logger.error(f"Failed to update {key} in {env_file}: {e}")
        # Fallback to set_key
        set_key(env_file, key, value)


class TokenCaptureServer(BaseHTTPRequestHandler):
    """HTTP server to capture the request token from Zerodha redirect"""
    
    request_token = None
    
    def do_GET(self):
        """Handle GET request from Zerodha redirect"""
        try:
            # Print EVERYTHING about the request for debugging
            print(f"\n" + "="*60)
            print(f"📥 INCOMING REQUEST DETECTED!")
            print(f"🔗 Full URL Path: {self.path}")
            print(f"🌐 Client Address: {self.client_address}")
            print(f"� Headers:")
            for header, value in self.headers.items():
                print(f"   {header}: {value}")
            print(f"="*60)
            
            # Parse the URL to extract request_token
            parsed_url = urlparse(self.path)
            query_params = parse_qs(parsed_url.query)
            
            print(f"🔍 Parsed URL components:")
            print(f"   Scheme: {parsed_url.scheme}")
            print(f"   Netloc: {parsed_url.netloc}")
            print(f"   Path: {parsed_url.path}")
            print(f"   Query: {parsed_url.query}")
            print(f"   Fragment: {parsed_url.fragment}")
            print(f"🔍 Query parameters: {query_params}")
            
            # Handle favicon requests (ignore them)
            if parsed_url.path == '/favicon.ico':
                print(f"🔍 Favicon request (ignoring)")
                self.send_response(404)
                self.end_headers()
                return
            
            # Handle both root path (/) and callback path (/callback)
            if parsed_url.path not in ['/', '/callback']:
                print(f"⚠️  Unexpected path: {parsed_url.path}")
                print(f"Expected: / or /callback")
            
            if 'request_token' in query_params:
                TokenCaptureServer.request_token = query_params['request_token'][0]
                print(f"✅ Request token extracted: {TokenCaptureServer.request_token}")
                
                # Send success response to browser
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                success_html = """
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Kite Utils - Token Captured</title>
                    <style>
                        body { font-family: Arial, sans-serif; text-align: center; margin-top: 50px; }
                        .success { color: #28a745; font-size: 24px; }
                        .info { color: #6c757d; margin-top: 20px; }
                    </style>
                </head>
                <body>
                    <h1 class="success">✅ Request Token Captured Successfully!</h1>
                    <p class="info">You can now close this browser tab.</p>
                    <p class="info">The authentication process will continue automatically...</p>
                </body>
                </html>
                """
                self.wfile.write(success_html.encode())
                logger.info(f"✅ Request token captured: {TokenCaptureServer.request_token[:10]}...")
            else:
                print(f"❌ No request_token found in URL parameters")
                print(f"   Available parameters: {list(query_params.keys())}")
                
                # Send error response
                self.send_response(400)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                error_html = """
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Kite Utils - Error</title>
                    <style>
                        body { font-family: Arial, sans-serif; text-align: center; margin-top: 50px; }
                        .error { color: #dc3545; font-size: 24px; }
                    </style>
                </head>
                <body>
                    <h1 class="error">❌ No Request Token Found</h1>
                    <p>Please ensure you completed the login process correctly.</p>
                </body>
                </html>
                """
                self.wfile.write(error_html.encode())
                
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            self.send_response(500)
            self.end_headers()
    
    def do_POST(self):
        """Handle POST request (in case Zerodha sends POST instead of GET)"""
        print(f"\n📮 POST REQUEST RECEIVED!")
        print(f"🔗 URL Path: {self.path}")
        print(f"📋 Headers: {dict(self.headers)}")
        
        # Try to read POST data
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length).decode('utf-8')
                print(f"📦 POST Data: {post_data}")
        except Exception as e:
            print(f"❌ Error reading POST data: {e}")
        
        # Send response
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"POST request received")
    
    def do_OPTIONS(self):
        """Handle OPTIONS request (CORS preflight)"""
        print(f"\n🔧 OPTIONS REQUEST RECEIVED!")
        print(f"🔗 URL Path: {self.path}")
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.end_headers()

    def log_message(self, format, *args):
        """Custom logging to see all server activity"""
        print(f"🖥️ Server Log: {format % args}")


class TokenManager:
    """Full-featured token manager with refresh token support"""
    
    def __init__(self):
        self.api_key = os.getenv('KITE_API_KEY')
        self.api_secret = os.getenv('KITE_API_SECRET')
        self.access_token = os.getenv('KITE_ACCESS_TOKEN')
        self.refresh_token = os.getenv('KITE_REFRESH_TOKEN')
        self.token_file = 'token_data.json'
        self.env_file = '.env'
        
        if not all([self.api_key, self.api_secret]):
            raise ValueError("API_KEY and API_SECRET must be set in .env file")
    
    def save_token_data(self, access_token, refresh_token=None):
        """Save token data with timestamp"""
        token_data = {
            'access_token': access_token,
            'refresh_token': refresh_token or self.refresh_token,
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(hours=6)).isoformat()
        }
        
        # Save to JSON file
        with open(self.token_file, 'w') as f:
            json.dump(token_data, f, indent=2)
        
        # Update .env file - update both ACCESS_TOKEN and KITE_ACCESS_TOKEN
        update_env_key(self.env_file, 'ACCESS_TOKEN', access_token)
        update_env_key(self.env_file, 'KITE_ACCESS_TOKEN', access_token)
        if refresh_token:
            update_env_key(self.env_file, 'KITE_REFRESH_TOKEN', refresh_token)
        
        # Update instance variables
        self.access_token = access_token
        if refresh_token:
            self.refresh_token = refresh_token
            
        logger.info("Token data saved successfully")


def _start_token_capture_server(login_url, port=8080):
    """
    Start a local HTTP server to automatically capture the request token
    
    Args:
        login_url (str): The Kite login URL
        port (int): Port number for local server
        
    Returns:
        str: Captured request token or None if failed
    """
    print(f"\n🚀 Starting automated token capture...")
    print("-" * 40)
    
    # Reset the captured token
    TokenCaptureServer.request_token = None
    
    # Try multiple ports if the primary one is in use
    ports_to_try = [port, 8080, 8888, 9000, 5000, 3000]
    # Remove duplicates while preserving order
    ports_to_try = list(dict.fromkeys(ports_to_try))
    
    server = None
    used_port = None
    
    for try_port in ports_to_try:
        try:
            server = HTTPServer(('127.0.0.1', try_port), TokenCaptureServer)
            used_port = try_port
            print(f"✅ Local server started on http://127.0.0.1:{used_port}")
            break
        except OSError as e:
            if e.errno == 48:  # Address already in use
                print(f"⚠️  Port {try_port} is in use, trying next...")
                continue
            else:
                raise
    
    if server is None:
        print(f"❌ Could not start server on any port")
        return None
    
    try:
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.daemon = True
        server_thread.start()
        
        print(f"🔗 Server will capture requests at: http://127.0.0.1:{used_port}/")
        print(f"🔗 Server also handles: http://127.0.0.1:{used_port}/callback")
        
        # IMPORTANT: Check if the redirect URL in Kite app matches our server port
        print(f"\n⚠️  IMPORTANT: Make sure your Kite App redirect URL is set to:")
        print(f"   http://127.0.0.1:{used_port}/")
        print(f"   or http://127.0.0.1:{used_port}/callback")
        
        print(f"\n🌐 Opening Kite login page...")
        
        # Open browser with the login URL
        try:
            webbrowser.open(login_url)
            print("✅ Browser opened automatically")
        except Exception as e:
            print(f"❌ Could not open browser: {e}")
            print(f"Please manually open: {login_url}")
        
        print(f"\n📋 Please complete the following steps:")
        print("1. 🔐 Login with your Zerodha username/password")
        print("2. 📱 Complete any 2FA if prompted")
        print("3. ⏱️  Wait for automatic token capture...")
        
        # Wait for token capture with timeout
        timeout = 300  # 5 minutes timeout
        start_time = time.time()
        
        print(f"\n⏳ Waiting for login completion (timeout: {timeout}s)...")
        
        while TokenCaptureServer.request_token is None:
            if time.time() - start_time > timeout:
                print(f"\n⏰ Timeout reached ({timeout}s). Login not completed.")
                break
                
            time.sleep(1)
            
            # Show progress indicator
            elapsed = int(time.time() - start_time)
            if elapsed % 10 == 0 and elapsed > 0:
                print(f"⏳ Still waiting... ({elapsed}s elapsed)")
        
        # Shutdown server
        server.shutdown()
        server.server_close()
        
        if TokenCaptureServer.request_token:
            print(f"\n✅ SUCCESS! Request token captured automatically!")
            return TokenCaptureServer.request_token
        else:
            print(f"\n❌ Failed to capture token automatically")
            print(f"💡 Falling back to manual method...")
            return None
            
    except Exception as e:
        logger.error(f"Error starting token capture server: {e}")
        print(f"❌ Server error: {e}")
        print(f"💡 Falling back to manual method...")
        if server:
            try:
                server.shutdown()
                server.server_close()
            except:
                pass
        return None


def _manual_token_capture(login_url):
    """
    Manual token capture method (fallback)
    
    Args:
        login_url (str): The Kite login URL
        
    Returns:
        str: Request token entered by user
    """
    from kite_utils.url_utils import extract_token_from_url
    
    print(f"\n📋 MANUAL TOKEN CAPTURE")
    print("-" * 30)
    print(f"🌐 Login URL: {login_url}")
    
    # Try to open browser
    try:
        webbrowser.open(login_url)
        print("✅ Browser opened automatically")
    except:
        print("❌ Could not open browser automatically")
        print("Please copy and paste the URL above into your browser")
    
    print(f"\n📋 STEPS:")
    print("1. Login with your Zerodha username/password")
    print("2. Complete any 2FA if prompted")
    print("3. Copy the FULL redirect URL from your browser")
    
    print(f"\n📋 COPY THE FULL URL:")
    print("The redirect URL will look like:")
    print("http://127.0.0.1/?request_token=ABC123XYZ&action=login&status=success")
    print("^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^")
    print("                    Copy the ENTIRE URL above!")
    
    # Get request token from user
    print(f"\n🔧 PASTE URL OR TOKEN:")
    print("-" * 30)
    
    while True:
        user_input = input("Paste the full URL or just the token: ").strip()
        
        if not user_input:
            print("❌ Input cannot be empty")
            continue
        
        # Try to extract token from URL or use as-is if it's just a token
        request_token = extract_token_from_url(user_input)
        
        if request_token:
            print(f"✅ Token extracted: {request_token}")
            return request_token
        
        # If extraction failed and input is long enough, maybe it's a raw token
        if len(user_input) >= 10:
            print(f"⚠️  Could not parse as URL, using input as token directly")
            return user_input
        
        print("❌ Could not extract request_token. Please paste the full URL or token.")
        continue


def generate_access_token(interactive=True, auto_capture=True):
    """
    Generate access token interactively or programmatically
    
    Args:
        interactive (bool): If True, opens browser and guides user through process
        auto_capture (bool): If True, automatically captures request token via local server
    
    Returns:
        tuple: (access_token, refresh_token) or (None, None) on failure
    """
    API_KEY = os.getenv('KITE_API_KEY')
    API_SECRET = os.getenv('KITE_API_SECRET')
    
    if not API_KEY or not API_SECRET:
        logger.error("Missing API credentials in .env file")
        return None, None
    
    kite = KiteConnect(api_key=API_KEY)
    login_url = kite.login_url()
    
    if interactive:
        print("🔑 Automated Zerodha Token Generator")
        print("=" * 50)
        print(f"✅ API Key: {API_KEY}")
        print(f"✅ API Secret: {'*' * len(API_SECRET)}")
        
        if auto_capture:
            # Start local server to capture request token automatically
            # Use port 8000 to match the Kite app configuration
            server_port = 8000
            request_token = _start_token_capture_server(login_url, server_port)
            
            # If auto capture failed, fall back to manual
            if not request_token:
                request_token = _manual_token_capture(login_url)
        else:
            # Use manual method directly
            request_token = _manual_token_capture(login_url)
            
        # If still no token, return failure
        if not request_token:
            print("❌ Failed to obtain request token")
            return None, None
            
    else:
        # Non-interactive mode - would need request_token passed as parameter
        logger.error("Non-interactive mode requires request_token parameter")
        return None, None
    
    try:
        # Generate session
        data = kite.generate_session(request_token, api_secret=API_SECRET)
        access_token = data["access_token"]
        refresh_token = data["refresh_token"]
        
        if interactive:
            print(f"\n✅ SUCCESS! Tokens Generated")
            print("=" * 50)
            print(f"🔑 Access Token: {access_token}")
            print(f"🔄 Refresh Token: {refresh_token}")
        
        # Update .env file - update both ACCESS_TOKEN and KITE_ACCESS_TOKEN
        # 1. Project-root .env (relative path from CWD)
        update_env_key('.env', 'ACCESS_TOKEN', access_token)
        update_env_key('.env', 'KITE_ACCESS_TOKEN', access_token)
        if refresh_token:
            update_env_key('.env', 'KITE_REFRESH_TOKEN', refresh_token)

        # 2. kite_utils_package/.env — the file that SimpleTokenManager reads via
        #    dotenv find_dotenv (searches upward from this module's directory).
        #    Keeping both files in sync avoids a stale-token error on next init.
        _pkg_env = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
        if os.path.exists(_pkg_env):
            update_env_key(_pkg_env, 'KITE_ACCESS_TOKEN', access_token)
            if refresh_token:
                update_env_key(_pkg_env, 'KITE_REFRESH_TOKEN', refresh_token)
        
        if interactive:
            print(f"\n✅ Updated .env file successfully")
            
            # Test the connection
            print(f"\n🧪 Testing Connection...")
            kite.set_access_token(access_token)
            profile = kite.profile()
            
            print(f"✅ Connection successful!")
            print(f"👤 User: {profile.get('user_name', 'Unknown')}")
            print(f"🆔 User ID: {profile.get('user_id', 'Unknown')}")
            
            print(f"\n🎉 ALL DONE!")
        
        return access_token, refresh_token
        
    except Exception as e:
        logger.error(f"Failed to generate tokens: {e}")
        if interactive:
            print(f"❌ Failed to generate tokens: {e}")
        return None, None


def validate_token(access_token=None):
    """
    Validate if access token works
    
    Args:
        access_token (str): Token to validate, uses env var if None
    
    Returns:
        bool: True if token is valid
    """
    API_KEY = os.getenv('KITE_API_KEY')
    token_to_test = access_token or os.getenv('KITE_ACCESS_TOKEN', '').strip("'\"")
    
    if not API_KEY or not token_to_test:
        return False
        
    try:
        kite = KiteConnect(api_key=API_KEY)
        kite.set_access_token(token_to_test)
        
        # Test API call
        profile = kite.profile()
        logger.info(f"Token validated for user: {profile.get('user_name', 'Unknown')}")
        return True
        
    except Exception as e:
        logger.error(f"Token validation failed: {e}")
        return False


def get_token_status():
    """
    Get comprehensive token status information
    
    Returns:
        dict: Status information including validity, credentials, etc.
    """
    API_KEY = os.getenv('KITE_API_KEY')
    API_SECRET = os.getenv('KITE_API_SECRET')
    ACCESS_TOKEN = os.getenv('KITE_ACCESS_TOKEN')
    REFRESH_TOKEN = os.getenv('KITE_REFRESH_TOKEN')
    
    return {
        'access_token_valid': validate_token(),
        'needs_manual_refresh': not validate_token(),
        'api_credentials_set': bool(API_KEY and API_SECRET),
        'access_token_set': bool(ACCESS_TOKEN),
        'refresh_token_set': bool(REFRESH_TOKEN),
        'api_key': API_KEY[:8] + '...' if API_KEY else None,
        'last_validated': datetime.now().isoformat()
    }


def get_authenticated_kite_instance():
    """
    Get authenticated KiteConnect instance
    
    Returns:
        KiteConnect: Authenticated instance
        
    Raises:
        Exception: If token is invalid or missing
    """
    if not validate_token():
        raise Exception(
            "Invalid access token. Please generate a new one:\n"
            "1. Run: from kite_utils.auth import generate_access_token; generate_access_token()\n"
            "2. Or manually update KITE_ACCESS_TOKEN in .env file"
        )
    
    kite = KiteConnect(api_key=os.getenv('KITE_API_KEY'))
    kite.set_access_token(os.getenv('KITE_ACCESS_TOKEN'))
    return kite


def get_user_profile(kite_instance=None):
    """
    Get user profile from Kite
    
    Args:
        kite_instance: Optional KiteConnect instance. If not provided, will create one.
        
    Returns:
        dict: User profile information
    """
    try:
        if kite_instance is None:
            kite_instance = get_authenticated_kite_instance()
        
        profile = kite_instance.profile()
        logger.info("Successfully retrieved user profile")
        return profile
    except Exception as e:
        logger.error(f"Failed to get user profile: {e}")
        return None


def refresh_access_token(refresh_token=None):
    """
    Refresh access token using refresh token
    
    Args:
        refresh_token: Refresh token to use. If not provided, will use from environment
        
    Returns:
        tuple: (access_token, new_refresh_token) or (None, None) on failure
    """
    try:
        api_key = os.getenv('KITE_API_KEY')
        api_secret = os.getenv('KITE_API_SECRET')
        refresh_token = refresh_token or os.getenv('KITE_REFRESH_TOKEN')
        
        if not all([api_key, api_secret, refresh_token]):
            logger.error("Missing API credentials or refresh token")
            return None, None
        
        kite = KiteConnect(api_key=api_key)
        token_data = kite.renew_access_token(
            refresh_token=refresh_token,
            api_secret=api_secret
        )
        
        # Save new tokens
        access_token = token_data.get('access_token')
        new_refresh_token = token_data.get('refresh_token')
        
        if access_token:
            update_env_key('.env', 'ACCESS_TOKEN', access_token)
            update_env_key('.env', 'KITE_ACCESS_TOKEN', access_token)
            if new_refresh_token:
                update_env_key('.env', 'KITE_REFRESH_TOKEN', new_refresh_token)
            
            logger.info("✅ Access token refreshed successfully")
            return access_token, new_refresh_token
        
        return None, None
        
    except Exception as e:
        logger.error(f"Failed to refresh access token: {e}")
        return None, None


def interactive_token_generation():
    """
    Interactive token generation - wrapper for generate_access_token with automation
    
    Returns:
        tuple: (access_token, refresh_token) or (None, None) on failure
    """
    return generate_access_token(interactive=True, auto_capture=True)


def generate_access_token_automated():
    """
    Fully automated token generation (convenience function)
    
    This function will:
    1. Start a local HTTP server
    2. Open browser for Zerodha login
    3. Automatically capture the request token
    4. Generate and save access tokens
    
    Returns:
        tuple: (access_token, refresh_token) or (None, None) on failure
    """
    return generate_access_token(interactive=True, auto_capture=True)


def _send_telegram_message(bot_token, chat_id, message):
    """
    Send a message via Telegram Bot API
    
    Args:
        bot_token (str): Telegram bot token
        chat_id (str): Telegram chat ID
        message (str): Message to send
        
    Returns:
        bool: True if message sent successfully
    """
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": False
        }
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()
        logger.info("Telegram message sent successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")
        return False


def _get_telegram_updates(bot_token, offset=None, timeout=60):
    """
    Get updates (messages) from Telegram Bot API using long polling
    
    Args:
        bot_token (str): Telegram bot token
        offset (int): Update offset to avoid getting old messages
        timeout (int): Long polling timeout in seconds
        
    Returns:
        list: List of updates
    """
    try:
        url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
        params = {
            "timeout": timeout,
            "allowed_updates": ["message"]
        }
        if offset:
            params["offset"] = offset
            
        response = requests.get(url, params=params, timeout=timeout + 10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("ok"):
            return data.get("result", [])
        return []
    except Exception as e:
        logger.error(f"Failed to get Telegram updates: {e}")
        return []


def _extract_request_token_from_message(message_text):
    """
    Extract request token from a message containing the redirect URL
    
    Args:
        message_text (str): Message text that may contain URL or token
        
    Returns:
        str: Request token or None
    """
    from kite_utils.url_utils import extract_token_from_url
    
    if not message_text:
        return None
    
    message_text = message_text.strip()
    
    # Try to extract from URL
    token = extract_token_from_url(message_text)
    if token:
        return token
    
    # Check if it looks like a raw token (alphanumeric, reasonable length)
    if len(message_text) >= 10 and message_text.isalnum():
        return message_text
    
    return None


def generate_access_token_via_telegram(bot_token=None, chat_id=None, timeout=300):
    """
    Generate access token via Telegram interaction
    
    This function will:
    1. Send the Kite login URL to Telegram
    2. Wait for user to click URL, login, and paste redirect URL back
    3. Extract request token from the pasted URL
    4. Generate and save access tokens
    
    Args:
        bot_token (str): Telegram bot token. Uses TELEGRAM_BOT_TOKEN env var if None
        chat_id (str): Telegram chat ID. Uses TELEGRAM_CHAT_ID env var if None
        timeout (int): Timeout in seconds to wait for response (default: 300 = 5 minutes)
    
    Returns:
        tuple: (access_token, refresh_token) or (None, None) on failure
        
    Environment Variables:
        TELEGRAM_BOT_TOKEN: Your Telegram bot token from @BotFather
        TELEGRAM_CHAT_ID: Your Telegram chat ID (can get from @userinfobot)
        KITE_API_KEY: Zerodha API key
        KITE_API_SECRET: Zerodha API secret
    """
    # Get credentials
    bot_token = bot_token or os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID')
    API_KEY = os.getenv('KITE_API_KEY')
    API_SECRET = os.getenv('KITE_API_SECRET')
    
    # Validate required credentials
    if not bot_token:
        logger.error("TELEGRAM_BOT_TOKEN not set in environment")
        print("❌ TELEGRAM_BOT_TOKEN not set. Please set it in .env file")
        return None, None
    
    if not chat_id:
        logger.error("TELEGRAM_CHAT_ID not set in environment")
        print("❌ TELEGRAM_CHAT_ID not set. Please set it in .env file")
        return None, None
    
    if not API_KEY or not API_SECRET:
        logger.error("Missing Kite API credentials in .env file")
        print("❌ KITE_API_KEY or KITE_API_SECRET not set in .env file")
        return None, None
    
    print("🔑 Telegram-based Zerodha Token Generator")
    print("=" * 50)
    print(f"✅ API Key: {API_KEY}")
    print(f"✅ Bot Token: {bot_token[:10]}...")
    print(f"✅ Chat ID: {chat_id}")
    
    # Initialize Kite
    kite = KiteConnect(api_key=API_KEY)
    login_url = kite.login_url()
    
    # Get current update offset to ignore old messages
    print("\n📡 Connecting to Telegram...")
    updates = _get_telegram_updates(bot_token, timeout=1)
    last_update_id = updates[-1]["update_id"] + 1 if updates else None
    
    # Send login URL to Telegram
    message = f"""🔐 <b>Zerodha Kite Login</b>

Please click the link below to login:
{login_url}

After logging in, you'll be redirected. 
<b>Copy the FULL redirect URL</b> and paste it here.

The URL will look like:
<code>http://127.0.0.1/?request_token=ABC123&action=login&status=success</code>

⏱️ Waiting for your response (timeout: {timeout}s)..."""

    print("\n📤 Sending login URL to Telegram...")
    if not _send_telegram_message(bot_token, chat_id, message):
        print("❌ Failed to send message to Telegram")
        return None, None
    
    print("✅ Login URL sent to Telegram")
    print(f"⏳ Waiting for response (timeout: {timeout}s)...")
    
    # Poll for response
    start_time = time.time()
    request_token = None
    
    while time.time() - start_time < timeout:
        elapsed = int(time.time() - start_time)
        
        # Show progress every 30 seconds
        if elapsed > 0 and elapsed % 30 == 0:
            print(f"⏳ Still waiting... ({elapsed}s elapsed)")
        
        # Get updates with long polling
        updates = _get_telegram_updates(bot_token, offset=last_update_id, timeout=10)
        
        for update in updates:
            update_id = update.get("update_id", 0)
            last_update_id = update_id + 1
            
            message_obj = update.get("message", {})
            msg_chat_id = str(message_obj.get("chat", {}).get("id", ""))
            msg_text = message_obj.get("text", "")
            
            # Only process messages from the expected chat
            if msg_chat_id != str(chat_id):
                continue
            
            # Try to extract token from message
            request_token = _extract_request_token_from_message(msg_text)
            
            if request_token:
                print(f"\n✅ Request token received from Telegram!")
                break
        
        if request_token:
            break
        
        time.sleep(1)
    
    if not request_token:
        timeout_msg = "⏰ Timeout! No valid redirect URL received."
        print(f"\n❌ {timeout_msg}")
        _send_telegram_message(bot_token, chat_id, f"❌ {timeout_msg}")
        return None, None
    
    # Generate access token
    print("\n🔄 Generating access token...")
    try:
        data = kite.generate_session(request_token, api_secret=API_SECRET)
        access_token = data["access_token"]
        refresh_token = data["refresh_token"]
        
        print(f"\n✅ SUCCESS! Tokens Generated")
        print("=" * 50)
        print(f"🔑 Access Token: {access_token}")
        print(f"🔄 Refresh Token: {refresh_token}")
        
        # Update .env files
        update_env_key('.env', 'ACCESS_TOKEN', access_token)
        update_env_key('.env', 'KITE_ACCESS_TOKEN', access_token)
        if refresh_token:
            update_env_key('.env', 'KITE_REFRESH_TOKEN', refresh_token)

        _pkg_env = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
        if os.path.exists(_pkg_env):
            update_env_key(_pkg_env, 'KITE_ACCESS_TOKEN', access_token)
            if refresh_token:
                update_env_key(_pkg_env, 'KITE_REFRESH_TOKEN', refresh_token)
        
        print(f"\n✅ Updated .env file successfully")
        
        # Test the connection
        print(f"\n🧪 Testing Connection...")
        kite.set_access_token(access_token)
        profile = kite.profile()
        
        user_name = profile.get('user_name', 'Unknown')
        user_id = profile.get('user_id', 'Unknown')
        
        print(f"✅ Connection successful!")
        print(f"👤 User: {user_name}")
        print(f"🆔 User ID: {user_id}")
        
        # Send success message to Telegram
        success_msg = f"""✅ <b>Token Generated Successfully!</b>

👤 User: {user_name}
🆔 User ID: {user_id}

Your access token has been saved and is ready to use."""
        _send_telegram_message(bot_token, chat_id, success_msg)
        
        print(f"\n🎉 ALL DONE!")
        
        return access_token, refresh_token
        
    except Exception as e:
        error_msg = f"Failed to generate tokens: {e}"
        logger.error(error_msg)
        print(f"❌ {error_msg}")
        _send_telegram_message(bot_token, chat_id, f"❌ {error_msg}")
        return None, None
