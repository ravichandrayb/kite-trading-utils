"""
Kite Utils Package

A comprehensive package for Zerodha Kite API utilities including:
- Token management and authentication
- Historical data fetching
- Options data fetching
- Trading utilities
- Data analysis helpers
"""

from .token_manager import SimpleTokenManager
from .auth import (
    generate_access_token, validate_token, get_user_profile,
    refresh_access_token, interactive_token_generation, generate_access_token_automated,
    get_token_status, TokenManager
)
from .data_fetcher import (
    KiteDataFetcher, fetch_historical_data, get_available_symbols,
    search_symbols, INSTRUMENT_TOKENS,
    # Options functionality
    OptionsDataFetcher, get_option_chain, get_expiry_dates,
    get_weekly_monthly_expiries, fetch_options_by_expiry_type,
    get_strike_data, get_multiple_strikes_data
)

__version__ = "1.0.0"
__author__ = "Trading System"

# Main exports
__all__ = [
    # Token Management
    'SimpleTokenManager', 'TokenManager',
    
    # Authentication
    'generate_access_token', 'validate_token', 'get_user_profile',
    'refresh_access_token', 'interactive_token_generation', 'generate_access_token_automated',
    'get_token_status',
    
    # Data Fetching
    'KiteDataFetcher', 'fetch_historical_data', 'get_available_symbols',
    'search_symbols', 'INSTRUMENT_TOKENS',
    
    # Options Data Fetching
    'OptionsDataFetcher', 'get_option_chain', 'get_expiry_dates',
    'get_weekly_monthly_expiries', 'fetch_options_by_expiry_type',
    'get_strike_data', 'get_multiple_strikes_data',
]