"""
Data Fetching Module

This module provides classes and functions for fetching historical market data
from Zerodha Kite API with support for:
- Historical data fetching with automatic chunking
- Multiple timeframes and symbols
- CSV export functionality
- Symbol search and management
"""

import pandas as pd
import os
import logging
from datetime import datetime, timedelta, date
from .token_manager import SimpleTokenManager
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Common instrument tokens (NSE)
INSTRUMENT_TOKENS = {
    'NIFTY50': 256265,
    'BANKNIFTY': 260105,
    'SENSEX': 265,
    'RELIANCE': 738561,
    'TCS': 2953217,
    'HDFCBANK': 341249,
    'INFY': 408065,
    'HINDUNILVR': 356865,
    'ICICIBANK': 1270529,
    'KOTAKBANK': 492033,
    'LT': 2939649,
    'SBIN': 779521,
    'ITC': 424961,
    'AXISBANK': 1510401,
    'BHARTIARTL': 2714625,
    'ASIANPAINT': 60417,
    'MARUTI': 2815745,
    'M&M': 519937,
    'SUNPHARMA': 3351297,
    'TITAN': 897537
}


class KiteDataFetcher:
    """
    Comprehensive data fetcher for Zerodha Kite API
    
    Features:
    - Automatic token management and refresh
    - Chunked data fetching for large date ranges
    - Multiple timeframe support
    - Symbol search and management
    - CSV export functionality
    """
    
    def __init__(self):
        self.token_manager = SimpleTokenManager()
        self.kite = None
        self._initialize_kite()
    
    def _initialize_kite(self):
        """Initialize KiteConnect with auto-refresh tokens"""
        try:
            self.kite = self.token_manager.get_authenticated_kite_instance()
            logger.info("KiteConnect initialized for data fetching")
        except Exception as e:
            logger.error(f"Failed to initialize KiteConnect: {e}")
            raise
    
    def _ensure_valid_connection(self):
        """Ensure valid connection"""
        try:
            self.kite.profile()
        except Exception as e:
            logger.warning(f"Connection test failed: {e}")
            self.kite = self.token_manager.get_authenticated_kite_instance()
            logger.info("Connection refreshed")
    
    def get_instrument_token(self, symbol):
        """Get instrument token for a symbol"""
        symbol_upper = symbol.upper()
        
        # Check predefined tokens first
        if symbol_upper in INSTRUMENT_TOKENS:
            return INSTRUMENT_TOKENS[symbol_upper]
        
        # Try to find in instruments list
        try:
            self._ensure_valid_connection()
            instruments = self.kite.instruments("NSE")
            
            for instrument in instruments:
                if instrument['tradingsymbol'] == symbol_upper:
                    token = instrument['instrument_token']
                    logger.info(f"Found token {token} for symbol {symbol_upper}")
                    return token
            
            logger.error(f"Instrument token not found for symbol: {symbol_upper}")
            return None
            
        except Exception as e:
            logger.error(f"Error fetching instruments: {e}")
            return None
    
    def fetch_historical_data(self, symbol, days=365, interval="day", 
                            from_date=None, to_date=None):
        """
        Fetch historical data for a symbol with automatic chunking for large date ranges
        
        Parameters:
        - symbol: Trading symbol (e.g., 'NIFTY50', 'RELIANCE')
        - days: Number of days back from today (if from_date not specified)
        - interval: Data interval ('minute', '3minute', '5minute', '15minute', 
                   '30minute', 'day')
        - from_date: Start date (datetime object)
        - to_date: End date (datetime object)
        
        Returns:
        - DataFrame with OHLCV data
        """
        self._ensure_valid_connection()
        
        # Get instrument token
        instrument_token = self.get_instrument_token(symbol)
        if not instrument_token:
            raise ValueError(f"Could not find instrument token for {symbol}")
        
        # Calculate date range
        if from_date is None or to_date is None:
            to_date = datetime.now()
            from_date = to_date - timedelta(days=days)
        
        logger.info(f"Fetching {interval} data for {symbol} from {from_date.date()} to {to_date.date()}")
        
        # Determine chunk size based on interval
        chunk_days = self._get_chunk_size(interval)
        total_days = (to_date - from_date).days
        
        if total_days <= chunk_days:
            # Single request
            return self._fetch_single_chunk(instrument_token, from_date, to_date, interval, symbol)
        else:
            # Multiple requests with chunking
            return self._fetch_chunked_data(instrument_token, from_date, to_date, interval, symbol, chunk_days)
    
    def _get_chunk_size(self, interval):
        """Get appropriate chunk size based on interval"""
        chunk_sizes = {
            'minute': 100,      # 100 days for minute data
            '3minute': 100,
            '5minute': 100,
            '15minute': 150,    # 150 days for 15-minute data
            '30minute': 150,
            'day': 200          # 200 days for daily data
        }
        return chunk_sizes.get(interval, 100)
    
    def _fetch_single_chunk(self, instrument_token, from_date, to_date, interval, symbol):
        """Fetch data for a single chunk"""
        try:
            logger.info(f"📥 Fetching {symbol} data: {from_date.date()} to {to_date.date()}")
            
            data = self.kite.historical_data(
                instrument_token=instrument_token,
                from_date=from_date,
                to_date=to_date,
                interval=interval
            )
            
            if not data:
                raise ValueError(f"No data received for {symbol}")
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # Rename columns to match expected format
            df.columns = [col.title() for col in df.columns]
            
            logger.info(f"✅ Received {len(df)} records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"❌ Error fetching data for {symbol}: {e}")
            raise
    
    def _fetch_chunked_data(self, instrument_token, from_date, to_date, interval, symbol, chunk_days):
        """Fetch data in chunks for large date ranges"""
        all_data = []
        current_date = from_date
        chunk_num = 1
        total_chunks = ((to_date - from_date).days // chunk_days) + 1
        
        logger.info(f"📊 Large date range detected. Splitting into {total_chunks} chunks of {chunk_days} days each...")
        
        while current_date < to_date:
            chunk_end = min(current_date + timedelta(days=chunk_days), to_date)
            
            try:
                logger.info(f"📥 Chunk {chunk_num}/{total_chunks}: {current_date.date()} to {chunk_end.date()}")
                
                chunk_data = self.kite.historical_data(
                    instrument_token=instrument_token,
                    from_date=current_date,
                    to_date=chunk_end,
                    interval=interval
                )
                
                if chunk_data:
                    chunk_df = pd.DataFrame(chunk_data)
                    chunk_df['date'] = pd.to_datetime(chunk_df['date'])
                    chunk_df.set_index('date', inplace=True)
                    chunk_df.columns = [col.title() for col in chunk_df.columns]
                    
                    all_data.append(chunk_df)
                    logger.info(f"✅ Chunk {chunk_num}: {len(chunk_df)} records")
                else:
                    logger.warning(f"⚠️  Chunk {chunk_num}: No data received")
                
            except Exception as e:
                logger.error(f"❌ Error in chunk {chunk_num}: {e}")
                # Continue with next chunk instead of failing completely
            
            current_date = chunk_end + timedelta(days=1)
            chunk_num += 1
            
            # Small delay to avoid rate limiting
            import time
            time.sleep(0.2)
        
        # Combine all chunks
        if not all_data:
            raise ValueError(f"No data received for {symbol} across all chunks")
        
        logger.info(f"Combining {len(all_data)} chunks...")
        combined_df = pd.concat(all_data, ignore_index=False)
        
        # Remove duplicates
        combined_df = combined_df[~combined_df.index.duplicated(keep='first')]
        combined_df.sort_index(inplace=True)
        
        logger.info(f"✅ Combined data: {len(combined_df)} total records for {symbol}")
        return combined_df
    
    def save_to_csv(self, df, symbol, interval="day", directory="data"):
        """Save DataFrame to CSV file"""
        os.makedirs(directory, exist_ok=True)
        
        start_date = df.index[0].strftime('%Y%m%d')
        end_date = df.index[-1].strftime('%Y%m%d')
        filename = f"{symbol.upper()}_{interval}_{start_date}_{end_date}.csv"
        filepath = os.path.join(directory, filename)
        
        df.to_csv(filepath)
        logger.info(f"Data saved to: {filepath}")
        
        return filepath
    
    def fetch_and_save(self, symbol, days=365, interval="day", 
                      from_date=None, to_date=None, directory="data"):
        """
        Fetch historical data and save to CSV
        
        Returns: (DataFrame, filepath)
        """
        try:
            df = self.fetch_historical_data(
                symbol=symbol, days=days, interval=interval,
                from_date=from_date, to_date=to_date
            )
            
            filepath = self.save_to_csv(df, symbol, interval, directory)
            
            logger.info(f"✅ {symbol.upper()} Data Downloaded Successfully!")
            logger.info(f"📊 Records: {len(df)}")
            logger.info(f"📅 Period: {df.index[0].date()} to {df.index[-1].date()}")
            logger.info(f"💾 Saved to: {filepath}")
            
            return df, filepath
            
        except Exception as e:
            logger.error(f"Error in fetch_and_save for {symbol}: {e}")
            raise
    
    def get_available_symbols(self):
        """Get list of available predefined symbols"""
        return list(INSTRUMENT_TOKENS.keys())
    
    def search_symbols(self, search_term, exchange="NSE", limit=10):
        """Search for symbols matching the search term"""
        try:
            self._ensure_valid_connection()
            instruments = self.kite.instruments(exchange)
            
            search_term = search_term.upper()
            matching_symbols = []
            
            for instrument in instruments:
                if (search_term in instrument['tradingsymbol'].upper() or 
                    search_term in instrument['name'].upper()):
                    matching_symbols.append({
                        'symbol': instrument['tradingsymbol'],
                        'name': instrument['name'],
                        'token': instrument['instrument_token'],
                        'exchange': instrument['exchange']
                    })
                    
                    if len(matching_symbols) >= limit:
                        break
            
            return matching_symbols
            
        except Exception as e:
            logger.error(f"Error searching symbols: {e}")
            return []


# Convenience functions
def fetch_historical_data(symbol, days=365, interval="day", from_date=None, to_date=None):
    """
    Convenience function to fetch historical data
    
    Returns: DataFrame with OHLCV data
    """
    fetcher = KiteDataFetcher()
    return fetcher.fetch_historical_data(symbol, days, interval, from_date, to_date)


def get_available_symbols():
    """Get list of available predefined symbols"""
    return list(INSTRUMENT_TOKENS.keys())


def search_symbols(search_term, limit=10):
    """Search for symbols"""
    fetcher = KiteDataFetcher()
    return fetcher.search_symbols(search_term, limit=limit)


class OptionsDataFetcher:
    """
    Options data fetcher for Zerodha Kite API
    
    Features:
    - Option chain data fetching
    - Support for weekly and monthly expiries
    - Strike price filtering
    - Historical options data
    """
    
    def __init__(self):
        self.token_manager = SimpleTokenManager()
        self.kite = None
        self._initialize_kite()
        self._option_instruments = None
    
    def _initialize_kite(self):
        """Initialize KiteConnect with auto-refresh tokens"""
        try:
            self.kite = self.token_manager.get_authenticated_kite_instance()
            logger.info("KiteConnect initialized for options data fetching")
        except Exception as e:
            logger.error(f"Failed to initialize KiteConnect: {e}")
            raise
    
    def _ensure_valid_connection(self):
        """Ensure valid connection"""
        try:
            self.kite.profile()
        except Exception as e:
            logger.warning(f"Connection test failed: {e}")
            self.kite = self.token_manager.get_authenticated_kite_instance()
            logger.info("Connection refreshed")
    
    def _load_option_instruments(self, exchange="NFO"):
        """Load option instruments for the given exchange"""
        if self._option_instruments is None:
            try:
                self._ensure_valid_connection()
                logger.info(f"Loading option instruments for {exchange}...")
                instruments = self.kite.instruments(exchange)
                self._option_instruments = [
                    inst for inst in instruments 
                    if inst['instrument_type'] in ['CE', 'PE']
                ]
                logger.info(f"Loaded {len(self._option_instruments)} option instruments")
            except Exception as e:
                logger.error(f"Error loading option instruments: {e}")
                raise
        
        return self._option_instruments
    
    def get_expiry_dates(self, symbol, exchange="NFO"):
        """Get all available expiry dates for a symbol"""
        try:
            instruments = self._load_option_instruments(exchange)
            expiries = set()
            
            for inst in instruments:
                if inst['name'].upper() == symbol.upper():
                    if inst['expiry']:
                        expiries.add(inst['expiry'].strftime('%Y-%m-%d'))
            
            sorted_expiries = sorted(list(expiries))
            logger.info(f"Found {len(sorted_expiries)} expiries for {symbol}")
            return sorted_expiries
            
        except Exception as e:
            logger.error(f"Error getting expiry dates for {symbol}: {e}")
            return []
    
    def get_weekly_monthly_expiries(self, symbol, exchange="NFO"):
        """Classify expiries as weekly or monthly"""
        try:
            expiries = self.get_expiry_dates(symbol, exchange)
            weekly_expiries = []
            monthly_expiries = []
            
            for exp_str in expiries:
                exp_date = datetime.strptime(exp_str, '%Y-%m-%d').date()
                
                # Check if it's a Thursday (weekly) or last Thursday of month (monthly)
                if exp_date.weekday() == 3:  # Thursday
                    # Check if it's the last Thursday of the month
                    next_week = exp_date + timedelta(days=7)
                    if next_week.month != exp_date.month:
                        monthly_expiries.append(exp_str)
                    else:
                        weekly_expiries.append(exp_str)
                else:
                    # Non-Thursday expiries (special cases)
                    monthly_expiries.append(exp_str)
            
            return {
                'weekly': weekly_expiries,
                'monthly': monthly_expiries,
                'all': expiries
            }
            
        except Exception as e:
            logger.error(f"Error classifying expiries for {symbol}: {e}")
            return {'weekly': [], 'monthly': [], 'all': []}
    
    def get_option_chain(self, symbol, expiry, exchange="NFO", strike_range=None):
        """
        Get option chain data for a symbol and expiry
        
        Parameters:
        - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY')
        - expiry: Expiry date in 'YYYY-MM-DD' format
        - exchange: Exchange (default: 'NFO')
        - strike_range: Dict with 'min' and 'max' strikes, or None for all
        
        Returns:
        - Dictionary with 'CE' and 'PE' DataFrames containing option data
        """
        try:
            self._ensure_valid_connection()
            instruments = self._load_option_instruments(exchange)
            
            # Parse expiry date
            if isinstance(expiry, str):
                expiry_date = datetime.strptime(expiry, '%Y-%m-%d').date()
            else:
                expiry_date = expiry
            
            logger.info(f"Fetching option chain for {symbol} expiry {expiry_date}")
            
            # Filter instruments for the symbol and expiry
            relevant_instruments = []
            for inst in instruments:
                if (inst['name'].upper() == symbol.upper() and 
                    inst['expiry'] and 
                    inst['expiry'].date() == expiry_date):
                    
                    # Apply strike range filter if provided
                    if strike_range:
                        strike = inst['strike']
                        if (strike < strike_range.get('min', 0) or 
                            strike > strike_range.get('max', float('inf'))):
                            continue
                    
                    relevant_instruments.append(inst)
            
            if not relevant_instruments:
                logger.warning(f"No option instruments found for {symbol} expiry {expiry_date}")
                return {'CE': pd.DataFrame(), 'PE': pd.DataFrame()}
            
            # Get LTP for all instruments
            instrument_tokens = [inst['instrument_token'] for inst in relevant_instruments]
            
            try:
                ltp_data = self.kite.ltp([f"{exchange}:{token}" for token in instrument_tokens])
            except Exception as e:
                logger.warning(f"Error fetching LTP data: {e}")
                ltp_data = {}
            
            # Process data
            ce_data = []
            pe_data = []
            
            for inst in relevant_instruments:
                token = inst['instrument_token']
                ltp_key = f"{exchange}:{token}"
                ltp = ltp_data.get(ltp_key, {}).get('last_price', 0)
                
                option_data = {
                    'strike': inst['strike'],
                    'symbol': inst['tradingsymbol'],
                    'token': token,
                    'ltp': ltp,
                    'expiry': inst['expiry'].strftime('%Y-%m-%d'),
                    'lot_size': inst['lot_size']
                }
                
                if inst['instrument_type'] == 'CE':
                    ce_data.append(option_data)
                else:
                    pe_data.append(option_data)
            
            # Convert to DataFrames and sort by strike
            ce_df = pd.DataFrame(ce_data).sort_values('strike') if ce_data else pd.DataFrame()
            pe_df = pd.DataFrame(pe_data).sort_values('strike') if pe_data else pd.DataFrame()
            
            logger.info(f"Found {len(ce_df)} CE and {len(pe_df)} PE options for {symbol}")
            
            return {'CE': ce_df, 'PE': pe_df}
            
        except Exception as e:
            logger.error(f"Error fetching option chain: {e}")
            return {'CE': pd.DataFrame(), 'PE': pd.DataFrame()}
    
    def get_option_historical_data(self, symbol, expiry, strike, option_type, 
                                 days=30, interval="day", from_date=None, to_date=None):
        """
        Get historical data for a specific option
        
        Parameters:
        - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY') 
        - expiry: Expiry date in 'YYYY-MM-DD' format
        - strike: Strike price
        - option_type: 'CE' or 'PE'
        - days: Number of days back (if from_date not specified)
        - interval: Data interval
        - from_date: Start date
        - to_date: End date
        """
        try:
            # Find the option instrument
            instruments = self._load_option_instruments()
            expiry_date = datetime.strptime(expiry, '%Y-%m-%d').date()
            
            option_instrument = None
            for inst in instruments:
                if (inst['name'].upper() == symbol.upper() and
                    inst['expiry'] and inst['expiry'].date() == expiry_date and
                    inst['strike'] == strike and
                    inst['instrument_type'] == option_type):
                    option_instrument = inst
                    break
            
            if not option_instrument:
                raise ValueError(f"Option not found: {symbol} {expiry} {strike} {option_type}")
            
            # Use existing historical data fetcher logic
            data_fetcher = KiteDataFetcher()
            
            # Calculate dates
            if from_date is None or to_date is None:
                to_date = datetime.now()
                from_date = to_date - timedelta(days=days)
            else:
                if isinstance(from_date, str):
                    from_date = datetime.strptime(from_date, '%Y-%m-%d')
                if isinstance(to_date, str):
                    to_date = datetime.strptime(to_date, '%Y-%m-%d')
            
            logger.info(f"Fetching historical data for {option_instrument['tradingsymbol']}")
            
            # Fetch data using instrument token
            data = data_fetcher.kite.historical_data(
                instrument_token=option_instrument['instrument_token'],
                from_date=from_date,
                to_date=to_date,
                interval=interval
            )
            
            if not data:
                logger.warning(f"No historical data found for {option_instrument['tradingsymbol']}")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            df.columns = [col.title() for col in df.columns]
            
            logger.info(f"Retrieved {len(df)} records for {option_instrument['tradingsymbol']}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching option historical data: {e}")
            return pd.DataFrame()
    
    def fetch_options_by_expiry_type(self, symbol, expiry_type="weekly", 
                                   strike_range=None, limit_expiries=3):
        """
        Fetch option chains for weekly or monthly expiries
        
        Parameters:
        - symbol: Underlying symbol
        - expiry_type: 'weekly', 'monthly', or 'all'
        - strike_range: Dict with 'min' and 'max' strikes
        - limit_expiries: Number of nearest expiries to fetch
        
        Returns:
        - Dict with expiry dates as keys and option chain data as values
        """
        try:
            expiry_data = self.get_weekly_monthly_expiries(symbol)
            
            if expiry_type == "weekly":
                target_expiries = expiry_data['weekly'][:limit_expiries]
            elif expiry_type == "monthly":
                target_expiries = expiry_data['monthly'][:limit_expiries]
            else:  # all
                target_expiries = expiry_data['all'][:limit_expiries]
            
            logger.info(f"Fetching {expiry_type} option chains for {symbol}: {target_expiries}")
            
            results = {}
            for expiry in target_expiries:
                chain_data = self.get_option_chain(symbol, expiry, strike_range=strike_range)
                if not chain_data['CE'].empty or not chain_data['PE'].empty:
                    results[expiry] = chain_data
            
            logger.info(f"Successfully fetched option chains for {len(results)} expiries")
            return results
            
        except Exception as e:
            logger.error(f"Error fetching options by expiry type: {e}")
            return {}
    
    def get_strike_data(self, symbol, strike, exchange="NFO", limit_expiries=None):
        """
        Get option data for a specific strike across multiple expiries
        
        Parameters:
        - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY')
        - strike: Strike price (e.g., 24000, 50000)
        - exchange: Exchange (default: 'NFO')
        - limit_expiries: Number of expiries to fetch (None for all)
        
        Returns:
        - Dictionary with 'CE' and 'PE' DataFrames for the specific strike
        """
        try:
            self._ensure_valid_connection()
            instruments = self._load_option_instruments(exchange)
            
            logger.info(f"Fetching {strike} strike data for {symbol}")
            
            # Filter instruments for the symbol and strike
            relevant_instruments = []
            for inst in instruments:
                if (inst['name'].upper() == symbol.upper() and 
                    inst['strike'] == strike and
                    inst['instrument_type'] in ['CE', 'PE']):
                    relevant_instruments.append(inst)
            
            if not relevant_instruments:
                logger.warning(f"No option instruments found for {symbol} strike {strike}")
                return {'CE': pd.DataFrame(), 'PE': pd.DataFrame()}
            
            # Sort by expiry date and limit if specified
            relevant_instruments.sort(key=lambda x: x['expiry'])
            if limit_expiries:
                relevant_instruments = relevant_instruments[:limit_expiries * 2]  # *2 for CE and PE
            
            # Get LTP for all instruments
            instrument_tokens = [inst['instrument_token'] for inst in relevant_instruments]
            
            try:
                ltp_data = self.kite.ltp([f"{exchange}:{token}" for token in instrument_tokens])
            except Exception as e:
                logger.warning(f"Error fetching LTP data: {e}")
                ltp_data = {}
            
            # Process data
            ce_data = []
            pe_data = []
            
            for inst in relevant_instruments:
                token = inst['instrument_token']
                ltp_key = f"{exchange}:{token}"
                ltp = ltp_data.get(ltp_key, {}).get('last_price', 0)
                
                option_data = {
                    'strike': inst['strike'],
                    'expiry': inst['expiry'].strftime('%Y-%m-%d'),
                    'symbol': inst['tradingsymbol'],
                    'token': token,
                    'ltp': ltp,
                    'lot_size': inst['lot_size'],
                    'days_to_expiry': (inst['expiry'].date() - date.today()).days
                }
                
                if inst['instrument_type'] == 'CE':
                    ce_data.append(option_data)
                else:
                    pe_data.append(option_data)
            
            # Convert to DataFrames and sort by expiry
            ce_df = pd.DataFrame(ce_data).sort_values('expiry') if ce_data else pd.DataFrame()
            pe_df = pd.DataFrame(pe_data).sort_values('expiry') if pe_data else pd.DataFrame()
            
            logger.info(f"Found {len(ce_df)} CE and {len(pe_df)} PE options for {symbol} strike {strike}")
            
            return {'CE': ce_df, 'PE': pe_df}
            
        except Exception as e:
            logger.error(f"Error fetching strike data: {e}")
            return {'CE': pd.DataFrame(), 'PE': pd.DataFrame()}
    
    def get_multiple_strikes_data(self, symbol, strikes, exchange="NFO", limit_expiries=None):
        """
        Get option data for multiple strikes
        
        Parameters:
        - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY')
        - strikes: List of strike prices (e.g., [24000, 24100, 24200])
        - exchange: Exchange (default: 'NFO')
        - limit_expiries: Number of expiries to fetch per strike (None for all)
        
        Returns:
        - Dictionary with strikes as keys and option data as values
        """
        try:
            logger.info(f"Fetching data for multiple strikes: {strikes} for {symbol}")
            
            results = {}
            for strike in strikes:
                strike_data = self.get_strike_data(symbol, strike, exchange, limit_expiries)
                if not strike_data['CE'].empty or not strike_data['PE'].empty:
                    results[strike] = strike_data
            
            logger.info(f"Successfully fetched data for {len(results)} strikes")
            return results
            
        except Exception as e:
            logger.error(f"Error fetching multiple strikes data: {e}")
            return {}


# Convenience functions for options
def get_option_chain(symbol, expiry, exchange="NFO", strike_range=None):
    """
    Convenience function to get option chain
    
    Returns: Dictionary with 'CE' and 'PE' DataFrames
    """
    fetcher = OptionsDataFetcher()
    return fetcher.get_option_chain(symbol, expiry, exchange, strike_range)


def get_expiry_dates(symbol, exchange="NFO"):
    """Get all available expiry dates for a symbol"""
    fetcher = OptionsDataFetcher()
    return fetcher.get_expiry_dates(symbol, exchange)


def get_weekly_monthly_expiries(symbol, exchange="NFO"):
    """Get weekly and monthly expiries for a symbol"""
    fetcher = OptionsDataFetcher()
    return fetcher.get_weekly_monthly_expiries(symbol, exchange)


def fetch_options_by_expiry_type(symbol, expiry_type="weekly", strike_range=None, limit_expiries=3):
    """
    Fetch option chains for weekly or monthly expiries
    
    Parameters:
    - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY')
    - expiry_type: 'weekly', 'monthly', or 'all'
    - strike_range: Dict with 'min' and 'max' strikes (optional)
    - limit_expiries: Number of nearest expiries to fetch (default: 3)
    
    Returns:
    - Dict with expiry dates as keys and option chain data as values
    
    Example:
    >>> data = fetch_options_by_expiry_type('NIFTY', 'weekly', {'min': 23000, 'max': 25000}, 2)
    >>> print(data.keys())  # Shows available expiry dates
    >>> ce_options = data['2024-12-12']['CE']  # Get CE options for specific expiry
    """
    fetcher = OptionsDataFetcher()
    return fetcher.fetch_options_by_expiry_type(symbol, expiry_type, strike_range, limit_expiries)


def get_strike_data(symbol, strike, exchange="NFO", limit_expiries=None):
    """
    Get option data for a specific strike across multiple expiries
    
    Parameters:
    - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY')
    - strike: Strike price (e.g., 24000, 50000)
    - exchange: Exchange (default: 'NFO')
    - limit_expiries: Number of expiries to fetch (None for all)
    
    Returns:
    - Dictionary with 'CE' and 'PE' DataFrames for the specific strike
    
    Example:
    >>> data = get_strike_data('NIFTY', 24000, limit_expiries=5)
    >>> ce_options = data['CE']  # All CE options for 24000 strike
    >>> pe_options = data['PE']  # All PE options for 24000 strike
    >>> print(ce_options[['expiry', 'ltp', 'days_to_expiry']])
    """
    fetcher = OptionsDataFetcher()
    return fetcher.get_strike_data(symbol, strike, exchange, limit_expiries)


def get_multiple_strikes_data(symbol, strikes, exchange="NFO", limit_expiries=None):
    """
    Get option data for multiple strikes
    
    Parameters:
    - symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY')
    - strikes: List of strike prices (e.g., [24000, 24100, 24200])
    - exchange: Exchange (default: 'NFO')
    - limit_expiries: Number of expiries to fetch per strike (None for all)
    
    Returns:
    - Dictionary with strikes as keys and option data as values
    
    Example:
    >>> data = get_multiple_strikes_data('NIFTY', [24000, 24100, 24200], limit_expiries=3)
    >>> strike_24000_ce = data[24000]['CE']  # CE options for 24000 strike
    >>> strike_24100_pe = data[24100]['PE']  # PE options for 24100 strike
    """
    fetcher = OptionsDataFetcher()
    return fetcher.get_multiple_strikes_data(symbol, strikes, exchange, limit_expiries)
