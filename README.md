# Kite Trading Utils

A comprehensive Python package for Zerodha Kite API integration, designed for algorithmic trading and market data analysis.

## 🚀 Features

- **Simple Authentication**: Easy token management and authentication flow
- **Historical Data Fetching**: Historical and real-time market data retrieval
- **Options Data Fetching**: Complete option chain data with live prices
- **Option Greeks**: Professional-grade Greeks calculation (Delta, Gamma, Theta, Vega, Rho)
- **Moneyness Classification**: ITM/ATM/OTM classification based on statistical analysis
- **Weekly/Monthly Detection**: Automatic classification of weekly vs monthly expiries
- **Symbol Management**: Predefined popular Indian stock symbols
- **Error Handling**: Robust error handling with helpful messages
- **Type Safety**: Full type hints for better IDE support

## 📦 Installation

### From GitHub (Recommended)

```bash
pip install git+https://github.com/ravichandrayb/kite-trading-utils.git
```

**Note:** Options features require `scipy` and `numpy` for Greeks calculations:
```bash
pip install scipy numpy
```

### From Source

```bash
git clone https://github.com/ravichandrayb/kite-trading-utils.git
cd kite-trading-utils
pip install -e .
```

## 🔧 Quick Start

### 1. Set up your environment

Create a `.env` file with your Kite API credentials:

```env
KITE_API_KEY=your_api_key_here
KITE_API_SECRET=your_api_secret_here
KITE_ACCESS_TOKEN=your_access_token_here
```

### 2. Basic Usage

```python
from kite_utils import SimpleTokenManager, KiteDataFetcher, get_symbols

# Initialize token manager
token_manager = SimpleTokenManager()

# Check if token is valid
if token_manager.is_token_valid():
    print("✅ Token is valid!")
    
    # Initialize data fetcher
    data_fetcher = KiteDataFetcher(token_manager.access_token)
    
    # Get available symbols
    symbols = get_symbols()
    print(f"Available symbols: {symbols[:5]}...")  # First 5 symbols
    
    # Fetch historical data
    data = data_fetcher.get_historical_data(
        symbol="NIFTY50",
        from_date="2024-01-01",
        to_date="2024-12-31",
        interval="day"
    )
    print(f"Fetched {len(data)} records")
    
else:
    print("❌ Token is invalid. Please generate a new token.")
```

### 3. Automated Token Generation (New! 🎉)

```python
from kite_utils import generate_access_token_automated

# Fully automated token generation
access_token, refresh_token = generate_access_token_automated()
if access_token:
    print(f"✅ Tokens generated automatically!")
    print(f"Access Token: {access_token[:20]}...")
else:
    print("❌ Token generation failed")
```

### 4. Interactive Token Generation (Legacy)

```python
from kite_utils import generate_access_token_interactive

# Manual token generation (with copy-paste)
token = generate_access_token_interactive()
print(f"Generated token: {token}")
```

## 📊 Options Data Fetching (New! 🎉)

### Quick Option Price Lookup

```python
from kite_utils import quick_nifty_ce, quick_nifty_pe, show_option_data

# Get NIFTY call option data
ce_data = quick_nifty_ce(26000)  # 26000 strike CE
pe_data = quick_nifty_pe(26000)  # 26000 strike PE

# Display with Greeks and moneyness
show_option_data(ce_data, "NIFTY 26000 CE")
```

**Output:**
```
🎯 NIFTY 26000 CE
Current Price: ₹26,186.45
----------------------------------------------------------------------
Expiry       Symbol                 LTP      Days  Moneyness    IV     Delta   
----------------------------------------------------------------------
2025-12-09   NIFTY25D0926000CE      ₹222.35  3     🟡 ATM        5.0%  0.954  
2025-12-30   NIFTY25DEC26000CE      ₹454.00  24    🟡 ATM        10.0% 0.672  
```

### Multiple Strikes Analysis

```python
from kite_utils import get_option_matrix, get_greeks_analysis

# Get option matrix for multiple strikes
strikes = [25800, 26000, 26200, 26400]
matrix_data = get_option_matrix(strikes, 'CE', 'NIFTY', days_limit=7)

# Greeks analysis
greeks_data = get_greeks_analysis('NIFTY', strikes, 'CE')
show_greeks_analysis(greeks_data, "NIFTY CE Greeks")
```

### Moneyness Classification

The package automatically classifies options based on statistical analysis:

- **🟢 ITM** - In The Money (high intrinsic value)
- **🟡 ATM** - At The Money (near current price)
- **🟠 OTM** - Out The Money (1 standard deviation)
- **🔴 Far OTM** - Far Out The Money (2 standard deviations)
- **🟣 Very Far OTM** - Beyond 2 standard deviations

### Option Greeks

All options include professional-grade Greeks:

```python
data = quick_nifty_ce(26000)
option = data[0]

print(f"Delta: {option['delta']:.3f}")      # Price sensitivity
print(f"Theta: ₹{option['theta']:.2f}")     # Daily time decay  
print(f"IV: {option['iv']*100:.1f}%")       # Implied volatility
print(f"Vega: {option['vega']:.2f}")        # Volatility sensitivity
```

### Advanced Options Usage

```python
from kite_utils import (
    OptionsDataFetcher, 
    get_weekly_monthly_expiries,
    fetch_options_by_expiry_type
)

# Weekly vs Monthly expiries
expiries = get_weekly_monthly_expiries('NIFTY')
print(f"Weekly: {expiries['weekly'][:3]}")
print(f"Monthly: {expiries['monthly'][:3]}")

# Fetch by expiry type
weekly_data = fetch_options_by_expiry_type(
    'NIFTY', 'weekly', 
    strike_range={'min': 25000, 'max': 27000}, 
    limit_expiries=2
)

# Class-based approach
fetcher = OptionsDataFetcher()
chain = fetcher.get_option_chain('BANKNIFTY', '2024-12-30')
strike_data = fetcher.get_strike_data('NIFTY', 26000, limit_expiries=5)
```

## 📊 Available Symbols

The package includes 20 predefined popular symbols:

```python
from kite_utils import get_symbols

symbols = get_symbols()
print(symbols)
# Output: ['NIFTY50', 'BANKNIFTY', 'RELIANCE', 'TCS', 'INFY', ...]
```

## 🤖 How Automated Token Generation Works

The new automated token generation eliminates the need for manual copy-pasting:

1. **🖥️ Local HTTP Server**: Starts a temporary server on `localhost:8000`
2. **🌐 Browser Integration**: Opens Zerodha login page automatically  
3. **🔄 Auto-Redirect**: Zerodha redirects to localhost after successful login
4. **🎯 Token Capture**: Server automatically captures the `request_token` from URL
5. **💾 Auto-Save**: Generates and saves access/refresh tokens to `.env` file
6. **🧹 Cleanup**: Server shuts down automatically after token capture

**Benefits:**
- ✅ No manual copy-pasting required
- ✅ Fully automated workflow  
- ✅ Error handling and fallback to manual mode
- ✅ User-friendly progress indicators
- ✅ Automatic cleanup and shutdown

## 🔐 Authentication Methods

### Method 1: Environment Variables

Set your credentials in `.env` file and use `SimpleTokenManager`:

```python
from kite_utils import SimpleTokenManager

token_manager = SimpleTokenManager()
access_token = token_manager.access_token
```

### Method 2: Manual Token Generation

```python
from kite_utils import generate_access_token

api_key = "your_api_key"
api_secret = "your_api_secret"
request_token = "request_token_from_kite_login"

access_token = generate_access_token(api_key, api_secret, request_token)
```

### Method 3: Automated Generation (Recommended)

```python
from kite_utils import generate_access_token_automated

# Fully automated - no manual steps required!
access_token, refresh_token = generate_access_token_automated()

# The function will:
# 1. Start local server on localhost:8080
# 2. Open browser for Zerodha login
# 3. Auto-capture request token after login
# 4. Generate and save tokens to .env file
```

### Method 4: Interactive Generation (Manual fallback)

```python
from kite_utils import generate_access_token_interactive

access_token = generate_access_token_interactive()
```

## 📈 Data Fetching Examples

### Historical Data

```python
from kite_utils import KiteDataFetcher

fetcher = KiteDataFetcher(access_token)

# Daily data
daily_data = fetcher.get_historical_data("RELIANCE", "2024-01-01", "2024-12-31", "day")

# Intraday data
intraday_data = fetcher.get_historical_data("NIFTY50", "2024-01-01", "2024-01-31", "15minute")

# With custom chunk size for large datasets
large_data = fetcher.get_historical_data(
    symbol="BANKNIFTY", 
    from_date="2023-01-01", 
    to_date="2024-12-31", 
    interval="15minute",
    chunk_days=30  # Fetch in 30-day chunks
)
```

### User Profile

```python
profile = fetcher.get_user_profile()
print(f"User: {profile.get('user_name')}")
print(f"Broker: {profile.get('broker')}")
```

## 🧪 Minimal Zero-Interaction Token Script

If you just want to drop in an automated token initializer, create a file like `init_kite_token.py` in ANY project that has a `.env` with your credentials:

```python
from kite_utils import generate_access_token_automated

print("Retrieving request token, generating access token, and saving it to .env (no user intervention needed)...")
generate_access_token_automated()
```

Run:
```bash
python init_kite_token.py
```

Your `.env` in the CURRENT WORKING DIRECTORY will be updated (not the package source). Both `ACCESS_TOKEN` and `KITE_ACCESS_TOKEN` are written (for backward compatibility) plus `KITE_REFRESH_TOKEN` if provided.

## 📂 Using In Other Projects

Installation (once):
```bash
pip install git+https://github.com/ravichandrayb/kite-trading-utils.git
```

Project `.env` template:
```env
KITE_API_KEY=your_api_key
KITE_API_SECRET=your_api_secret
# Leave these empty initially; they'll be filled automatically
ACCESS_TOKEN=
KITE_ACCESS_TOKEN=
KITE_REFRESH_TOKEN=
```

Generate tokens automatically (no prompts):
```python
from kite_utils import generate_access_token_automated

generate_access_token_automated()  # Updates this project's .env
```

Then use:
```python
from kite_utils import KiteDataFetcher, SimpleTokenManager

tm = SimpleTokenManager()
fetcher = KiteDataFetcher(tm.access_token)
print(fetcher.get_user_profile())
```

## 🔍 Env Resolution Rules

- The package writes to the `.env` in the current working directory (where you run the script).
- It does NOT modify the original cloned repo’s `.env` unless you run from that folder.
- Works the same in editable installs (`pip install -e`) or normal installs.
- To target a different file, run your script from its directory or extend the function to accept a path (can be added later).

## 🛠️ API Reference

### Classes

#### `SimpleTokenManager`
- `__init__()`: Initialize with environment variables
- `access_token`: Get the access token
- `is_token_valid()`: Check if token is valid
- `get_user_profile()`: Get user profile information

#### `KiteDataFetcher`
- `__init__(access_token)`: Initialize with access token
- `get_historical_data(symbol, from_date, to_date, interval, chunk_days)`: Fetch historical data
- `get_user_profile()`: Get user profile

### Functions

#### Authentication
- `generate_access_token(api_key, api_secret, request_token)`: Generate access token
- `generate_access_token_interactive()`: Interactive token generation
- `is_token_valid(access_token)`: Validate access token

#### Historical Data
- `fetch_historical_data(symbol, days, interval, from_date, to_date)`: Fetch historical OHLCV data
- `get_available_symbols()`: Get list of predefined symbols

#### Options Data
- `quick_nifty_ce(strike)`: Quick NIFTY call option lookup
- `quick_nifty_pe(strike)`: Quick NIFTY put option lookup  
- `quick_banknifty_ce(strike)`: Quick BANKNIFTY call option lookup
- `quick_banknifty_pe(strike)`: Quick BANKNIFTY put option lookup
- `get_option_chain(symbol, expiry, exchange, strike_range)`: Get complete option chain
- `get_strike_data(symbol, strike, exchange, limit_expiries)`: Get specific strike data across expiries
- `get_multiple_strikes_data(symbol, strikes, exchange, limit_expiries)`: Get multiple strikes data
- `get_weekly_monthly_expiries(symbol, exchange)`: Get classified weekly/monthly expiries
- `fetch_options_by_expiry_type(symbol, expiry_type, strike_range, limit_expiries)`: Fetch by expiry type

#### Option Greeks & Analysis
- `get_greeks_analysis(symbol, strikes, option_type, days_limit)`: Complete Greeks analysis
- `show_option_data(data, title, show_greeks)`: Display options with Greeks
- `show_greeks_analysis(data, title)`: Display detailed Greeks analysis
- `calculate_all_greeks(S, K, T, r, market_price, option_type)`: Calculate all Greeks
- `get_option_matrix(strikes, option_type, symbol, days_limit)`: Multi-strike analysis

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `KITE_API_KEY` | Your Kite Connect API key | Yes |
| `KITE_API_SECRET` | Your Kite Connect API secret | Yes |
| `KITE_ACCESS_TOKEN` | Your access token (optional if generating) | No |

### Supported Intervals

- `minute`
- `3minute`  
- `5minute`
- `10minute`
- `15minute`
- `30minute`
- `60minute`
- `day`

## 🚨 Error Handling

The package includes comprehensive error handling:

```python
from kite_utils import SimpleTokenManager
from kite_utils.exceptions import TokenError, DataFetchError

try:
    token_manager = SimpleTokenManager()
    if not token_manager.is_token_valid():
        raise TokenError("Invalid token")
        
except TokenError as e:
    print(f"Authentication error: {e}")
except DataFetchError as e:
    print(f"Data fetch error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This package is for educational and research purposes. Trading in financial markets involves risk. Always do your own research and consider consulting with a financial advisor before making trading decisions.

## 🐛 Issues & Support

If you encounter any issues or need support:

1. Check the [Issues](https://github.com/ravichandrayb/kite-trading-utils/issues) page
2. Create a new issue with:
   - Clear description of the problem
   - Code snippet to reproduce the issue
   - Error messages (if any)
   - Your environment details

## 📈 Roadmap

**Recently Added ✅:**
- [x] Options chain data support (with live prices)
- [x] Option Greeks calculation (Delta, Gamma, Theta, Vega, Rho)
- [x] ITM/ATM/OTM moneyness classification
- [x] Weekly/Monthly expiry detection
- [x] Strike-specific data fetching

**Coming Soon:**
- [ ] WebSocket integration for real-time data
- [ ] Advanced order management
- [ ] Strategy backtesting utilities
- [ ] Paper trading simulation
- [ ] Option strategy analysis (spreads, strangles, etc.)

---

**Made with ❤️ for the Indian trading community**
