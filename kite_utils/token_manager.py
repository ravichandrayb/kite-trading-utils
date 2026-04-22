"""
Token Management Module

This module provides classes and functions for managing Kite authentication tokens.
"""

import os
import logging
from kiteconnect import KiteConnect
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class SimpleTokenManager:
    """Simplified token manager without refresh token dependency"""
    
    def __init__(self):
        # Always reload .env with override=True so that a freshly written
        # KITE_ACCESS_TOKEN (e.g. from generate_access_token_automated) is
        # picked up even if the module-level load_dotenv() already ran.
        load_dotenv(override=True)
        self.api_key = os.getenv('KITE_API_KEY')
        self.api_secret = os.getenv('KITE_API_SECRET')
        self.access_token = os.getenv('KITE_ACCESS_TOKEN', '').strip("'\"")  # Remove quotes
        
        if not all([self.api_key, self.api_secret]):
            raise ValueError("API_KEY and API_SECRET must be set in .env file")
        
        if not self.access_token:
            raise ValueError("ACCESS_TOKEN must be set in .env file. Run: python daily_token.py")
    
    def validate_token(self, access_token=None):
        """Validate if access token works"""
        token_to_test = access_token or self.access_token
        
        if not token_to_test:
            return False
            
        try:
            kite = KiteConnect(api_key=self.api_key)
            kite.set_access_token(token_to_test)
            
            # Test API call
            profile = kite.profile()
            logger.info(f"Token validated for user: {profile.get('user_name', 'Unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"Token validation failed: {e}")
            return False
    
    def get_authenticated_kite_instance(self):
        """Get KiteConnect instance with valid access token"""
        if not self.validate_token():
            raise Exception(
                "Invalid access token. Please generate a new one:\n"
                "1. Run: python daily_token.py\n"
                "2. Or manually update KITE_ACCESS_TOKEN in .env file"
            )
        
        kite = KiteConnect(api_key=self.api_key)
        kite.set_access_token(self.access_token)
        return kite
    
    def get_token_status(self):
        """Get token status"""
        return {
            'access_token_valid': self.validate_token(),
            'needs_manual_refresh': not self.validate_token(),
            'api_credentials_set': bool(self.api_key and self.api_secret),
            'access_token_set': bool(self.access_token)
        }
    
    def is_token_valid(self) -> bool:
        """Alias for validate_token() — used by KiteExchangeClient."""
        return self.validate_token()

    def check_token_status(self):
        """Check token status with user-friendly response"""
        status = self.get_token_status()
        return {
            'is_valid': status['access_token_valid'],
            'needs_refresh': status['needs_manual_refresh'],
            'has_credentials': status['api_credentials_set'],
            'has_token': status['access_token_set'],
            'message': 'Token is valid' if status['access_token_valid'] else 'Token needs refresh'
        }
