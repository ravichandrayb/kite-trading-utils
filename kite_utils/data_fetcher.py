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
from datetime import datetime, timedelta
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
