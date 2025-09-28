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
from datetime import datetime, timedelta
from kiteconnect import KiteConnect
from dotenv import load_dotenv, set_key

load_dotenv()
logger = logging.getLogger(__name__)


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
        
        # Update .env file
        set_key(self.env_file, 'KITE_ACCESS_TOKEN', access_token)
        if refresh_token:
            set_key(self.env_file, 'KITE_REFRESH_TOKEN', refresh_token)
        
        # Update instance variables
        self.access_token = access_token
        if refresh_token:
            self.refresh_token = refresh_token
            
        logger.info("Token data saved successfully")


def generate_access_token(interactive=True):
    """
    Generate access token interactively or programmatically
    
    Args:
        interactive (bool): If True, opens browser and guides user through process
    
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
        print("🔑 Interactive Zerodha Token Generator")
        print("=" * 50)
        print(f"✅ API Key: {API_KEY}")
        print(f"✅ API Secret: {'*' * len(API_SECRET)}")
        
        print(f"\n📋 STEP 1: Login to Zerodha")
        print("-" * 30)
        print(f"🌐 Login URL: {login_url}")
        
        # Try to open browser
        try:
            webbrowser.open(login_url)
            print("✅ Browser opened automatically")
        except:
            print("❌ Could not open browser automatically")
            print("Please copy and paste the URL above into your browser")
        
        print(f"\n📋 STEP 2: Complete Login")
        print("-" * 30)
        print("1. Login with your Zerodha username/password")
        print("2. Complete any 2FA if prompted")
        print("3. You'll be redirected to a localhost URL")
        
        print(f"\n📋 STEP 3: Copy Request Token")
        print("-" * 30)
        print("The redirect URL will look like:")
        print("https://127.0.0.1/?request_token=ABC123XYZ&action=login&status=success")
        print("                                   ^^^^^^^^^ copy this part")
        
        # Get request token from user
        print(f"\n🔧 STEP 4: Generate Tokens")
        print("-" * 30)
        
        while True:
            request_token = input("Paste your request_token here: ").strip()
            
            if not request_token:
                print("❌ Request token cannot be empty")
                continue
            
            if len(request_token) < 10:
                print("❌ Request token seems too short. Please check and try again.")
                continue
            
            break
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
        
        # Update .env file
        set_key('.env', 'KITE_ACCESS_TOKEN', access_token)
        set_key('.env', 'KITE_REFRESH_TOKEN', refresh_token)
        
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
            set_key('.env', 'KITE_ACCESS_TOKEN', access_token)
            if new_refresh_token:
                set_key('.env', 'KITE_REFRESH_TOKEN', new_refresh_token)
            
            logger.info("✅ Access token refreshed successfully")
            return access_token, new_refresh_token
        
        return None, None
        
    except Exception as e:
        logger.error(f"Failed to refresh access token: {e}")
        return None, None


def interactive_token_generation():
    """
    Interactive token generation - wrapper for generate_access_token
    
    Returns:
        tuple: (access_token, refresh_token) or (None, None) on failure
    """
    return generate_access_token(interactive=True)
