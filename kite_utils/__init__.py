"""
Kite Utils Package

A comprehensive package for Zerodha Kite API utilities including:
- Token management and authentication
- Historical data fetching
- Trading utilities
- Data analysis helpers
"""

from .token_manager import SimpleTokenManager
from .auth import (
    generate_access_token, validate_token, get_user_profile,
    refresh_access_token, interactive_token_generation, generate_access_token_automated
)
from .data_fetcher import (
    KiteDataFetcher, fetch_historical_data, get_available_symbols,
    search_symbols, INSTRUMENT_TOKENS
)

__version__ = "1.0.0"
__author__ = "Your Name"

# Main exports
__all__ = [
    # Token Management
    'SimpleTokenManager',
    
    # Authentication
    'generate_access_token', 'validate_token', 'get_user_profile',
    'refresh_access_token', 'interactive_token_generation',
    
    # Data Fetching
    'KiteDataFetcher', 'fetch_historical_data', 'get_available_symbols',
    'search_symbols', 'INSTRUMENT_TOKENS',
]

__version__ = "1.0.0"
__author__ = "Trading System"

# Main exports - commonly used classes and functions
from .token_manager import SimpleTokenManager
from .data_fetcher import KiteDataFetcher

# Convenience imports
from .auth import (
    generate_access_token,
    validate_token,
    get_token_status,
    TokenManager,
    generate_access_token_automated
)

__all__ = [
    "SimpleTokenManager",
    "KiteDataFetcher", 
    "TokenManager",
    "generate_access_token",
    "validate_token",
    "get_token_status",
    "generate_access_token_automated"
]
