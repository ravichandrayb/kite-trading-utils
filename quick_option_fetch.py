#!/usr/bin/env python3
"""
Quick and simple option fetching without creating multiple files
"""

import os
import math
from dotenv import load_dotenv
from kiteconnect import KiteConnect
from datetime import date
from scipy.stats import norm
import numpy as np

# Load environment variables
load_dotenv()

# Initialize once
api_key = os.getenv('KITE_API_KEY')
access_token = os.getenv('KITE_ACCESS_TOKEN')
kite = KiteConnect(api_key=api_key)
kite.set_access_token(access_token)

def calculate_option_std_dev(current_price, days_to_expiry, implied_vol=0.15):
    """
    Calculate 1 standard deviation move for options
    
    Args:
        current_price: Current underlying price
        days_to_expiry: Days until expiry
        implied_vol: Implied volatility (default 15% for rough estimate)
    
    Returns:
        1 standard deviation move
    """
    # Convert days to years
    time_to_expiry = days_to_expiry / 365.0
    
    # Calculate 1 std dev move: S * σ * √T
    if time_to_expiry > 0:
        std_move = current_price * implied_vol * math.sqrt(time_to_expiry)
    else:
        std_move = current_price * 0.01  # 1% for very short expiry
    
    return std_move

def classify_option_moneyness(strike, current_price, option_type, days_to_expiry=7):
    """
    Classify option as ITM, ATM, OTM, Far OTM based on standard deviations
    
    Args:
        strike: Strike price
        current_price: Current underlying price  
        option_type: 'CE' or 'PE'
        days_to_expiry: Days to expiry for std dev calculation
    
    Returns:
        Classification string with color emoji
    """
    std_move = calculate_option_std_dev(current_price, days_to_expiry)
    
    if option_type == 'CE':  # Call options
        distance = strike - current_price
        if distance <= -std_move:
            return "🟢 ITM"      # Strike significantly below current (In The Money)
        elif distance <= 0:
            return "🟡 ATM"      # Strike near current (At The Money)  
        elif distance <= std_move:
            return "🟠 OTM"      # Strike within 1 std dev (Out The Money)
        elif distance <= 2 * std_move:
            return "🔴 Far OTM"  # Strike within 2 std dev (Far Out The Money)
        else:
            return "🟣 Very Far OTM"  # Strike beyond 2 std dev
    
    else:  # Put options (PE)
        distance = current_price - strike
        if distance <= -std_move:
            return "🟢 ITM"      # Strike significantly above current (In The Money)
        elif distance <= 0:
            return "🟡 ATM"      # Strike near current (At The Money)
        elif distance <= std_move:
            return "🟠 OTM"      # Strike within 1 std dev (Out The Money) 
        elif distance <= 2 * std_move:
            return "🔴 Far OTM"  # Strike within 2 std dev (Far Out The Money)
        else:
            return "🟣 Very Far OTM"  # Strike beyond 2 std dev

def black_scholes_call(S, K, T, r, sigma):
    """
    Calculate Black-Scholes call option price
    
    Args:
        S: Current stock price
        K: Strike price
        T: Time to expiration (in years)
        r: Risk-free interest rate
        sigma: Volatility
    
    Returns:
        Call option price
    """
    if T <= 0:
        return max(S - K, 0)
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    
    call_price = S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return call_price

def black_scholes_put(S, K, T, r, sigma):
    """
    Calculate Black-Scholes put option price
    
    Args:
        S: Current stock price
        K: Strike price
        T: Time to expiration (in years)
        r: Risk-free interest rate
        sigma: Volatility
    
    Returns:
        Put option price
    """
    if T <= 0:
        return max(K - S, 0)
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    
    put_price = K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
    return put_price

def calculate_implied_volatility(market_price, S, K, T, r, option_type='call', max_iterations=100, precision=1e-6):
    """
    Calculate implied volatility using Newton-Raphson method with better handling for short-term options
    
    Args:
        market_price: Current market price of the option
        S: Current stock price
        K: Strike price
        T: Time to expiration (in years)
        r: Risk-free interest rate
        option_type: 'call' or 'put'
        max_iterations: Maximum iterations
        precision: Convergence precision
    
    Returns:
        Implied volatility
    """
    if T <= 0:
        return 0
    
    # Calculate intrinsic and time value first
    intrinsic = 0
    if option_type.lower() == 'call':
        intrinsic = max(S - K, 0)
    else:
        intrinsic = max(K - S, 0)
    
    time_value = market_price - intrinsic
    if time_value <= 0:
        return 0.01  # Minimum volatility
    
    # For any short-to-medium term option, use time value approximation
    if T < 0.25:  # Less than ~90 days, use simplified approach
        # More accurate approximation: time_value ≈ 0.4 * S * σ * √T  
        # Rearranging: σ = time_value / (0.4 * S * √T)
        estimated_iv = time_value / (0.4 * S * math.sqrt(T))
        
        # Apply reasonable caps based on time to expiry
        if T < 0.02:  # < 7 days
            return max(0.05, min(0.30, estimated_iv))  # 5% to 30%
        elif T < 0.08:  # < 30 days  
            return max(0.10, min(0.50, estimated_iv))  # 10% to 50%
        else:  # 30-90 days
            return max(0.10, min(0.80, estimated_iv))  # 10% to 80%
    
    # Regular Newton-Raphson for longer-term options
    # Better initial guess based on moneyness
    if option_type.lower() == 'call':
        moneyness = S / K
    else:
        moneyness = K / S
    
    if moneyness > 1.1:
        sigma = 0.30  # Higher initial guess for ITM
    elif moneyness < 0.9:
        sigma = 0.35  # Higher initial guess for OTM
    else:
        sigma = 0.20  # Standard guess for ATM
    
    for i in range(max_iterations):
        try:
            if option_type.lower() == 'call':
                price = black_scholes_call(S, K, T, r, sigma)
                vega = calculate_vega(S, K, T, r, sigma)
            else:
                price = black_scholes_put(S, K, T, r, sigma)
                vega = calculate_vega(S, K, T, r, sigma)
            
            price_diff = price - market_price
            
            if abs(price_diff) < precision:
                return sigma
            
            if vega > 1e-10:  # Avoid division by very small numbers
                sigma_new = sigma - price_diff / vega
                sigma = max(0.05, min(0.60, sigma_new))  # Keep sigma between 5% and 60%
            else:
                break
        except:
            break
    
    return sigma

def calculate_delta(S, K, T, r, sigma, option_type='call'):
    """Calculate Delta (price sensitivity to underlying)"""
    if T <= 0:
        if option_type.lower() == 'call':
            return 1.0 if S > K else 0.0
        else:
            return -1.0 if S < K else 0.0
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    
    if option_type.lower() == 'call':
        return norm.cdf(d1)
    else:
        return norm.cdf(d1) - 1

def calculate_gamma(S, K, T, r, sigma):
    """Calculate Gamma (delta sensitivity to underlying)"""
    if T <= 0:
        return 0
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    return norm.pdf(d1) / (S * sigma * math.sqrt(T))

def calculate_theta(S, K, T, r, sigma, option_type='call'):
    """Calculate Theta (time decay)"""
    if T <= 0:
        return 0
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    
    if option_type.lower() == 'call':
        theta = (-S * norm.pdf(d1) * sigma / (2 * math.sqrt(T)) 
                 - r * K * math.exp(-r * T) * norm.cdf(d2)) / 365
    else:
        theta = (-S * norm.pdf(d1) * sigma / (2 * math.sqrt(T)) 
                 + r * K * math.exp(-r * T) * norm.cdf(-d2)) / 365
    
    return theta

def calculate_vega(S, K, T, r, sigma):
    """Calculate Vega (volatility sensitivity)"""
    if T <= 0:
        return 0
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    return S * norm.pdf(d1) * math.sqrt(T) / 100  # Divide by 100 for 1% change

def calculate_rho(S, K, T, r, sigma, option_type='call'):
    """Calculate Rho (interest rate sensitivity)"""
    if T <= 0:
        return 0
    
    d2 = (math.log(S / K) + (r - 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    
    if option_type.lower() == 'call':
        return K * T * math.exp(-r * T) * norm.cdf(d2) / 100
    else:
        return -K * T * math.exp(-r * T) * norm.cdf(-d2) / 100

def calculate_all_greeks(S, K, T, r, market_price, option_type='call'):
    """
    Calculate all Greeks for an option
    
    Returns:
        Dictionary with all Greeks and implied volatility
    """
    try:
        # Calculate implied volatility first
        iv = calculate_implied_volatility(market_price, S, K, T, r, option_type)
        
        # Calculate all Greeks using the implied volatility
        delta = calculate_delta(S, K, T, r, iv, option_type)
        gamma = calculate_gamma(S, K, T, r, iv)
        theta = calculate_theta(S, K, T, r, iv, option_type)
        vega = calculate_vega(S, K, T, r, iv)
        rho = calculate_rho(S, K, T, r, iv, option_type)
        
        return {
            'iv': iv,
            'delta': delta,
            'gamma': gamma,
            'theta': theta,
            'vega': vega,
            'rho': rho
        }
    except:
        return {
            'iv': 0, 'delta': 0, 'gamma': 0, 
            'theta': 0, 'vega': 0, 'rho': 0
        }

def get_option_price(symbol, strike, option_type='CE', expiry_days_limit=30, include_moneyness=True, include_greeks=True):
    """
    Simple function to get option price with moneyness classification and Greeks
    
    Args:
        symbol: 'NIFTY' or 'BANKNIFTY'
        strike: Strike price (e.g. 26000)
        option_type: 'CE' or 'PE'
        expiry_days_limit: Only show expiries within this many days
        include_moneyness: Include ITM/OTM classification
        include_greeks: Include option Greeks calculation
    
    Returns:
        List of option data with moneyness classification and Greeks
    """
    try:
        # Get current price for moneyness calculation
        current_price = get_current_nifty() if symbol == 'NIFTY' else get_current_banknifty()
        
        # Get instruments
        instruments = kite.instruments("NFO")
        
        # Filter for the specific option
        matching_options = [
            inst for inst in instruments 
            if (inst['name'] == symbol and 
                inst['instrument_type'] == option_type and
                inst['strike'] == strike and
                (inst['expiry'] - date.today()).days <= expiry_days_limit)
        ]
        
        if not matching_options:
            return []
        
        results = []
        for opt in matching_options:
            try:
                # Get price
                symbol_key = f"NFO:{opt['tradingsymbol']}"
                quote = kite.quote([symbol_key])
                ltp = quote[symbol_key]['last_price'] if symbol_key in quote else 0
                
                # Calculate days to expiry
                days_left = (opt['expiry'] - date.today()).days
                
                # Get moneyness classification
                moneyness = classify_option_moneyness(strike, current_price, option_type, days_left) if include_moneyness else ""
                
                # Calculate Greeks
                greeks = {}
                if include_greeks and ltp > 0 and days_left > 0:
                    time_to_expiry = days_left / 365.0
                    risk_free_rate = 0.06  # Approximate risk-free rate (6%)
                    option_type_bs = 'call' if option_type == 'CE' else 'put'
                    greeks = calculate_all_greeks(current_price, strike, time_to_expiry, risk_free_rate, ltp, option_type_bs)
                
                results.append({
                    'strike': opt['strike'],
                    'expiry': opt['expiry'].strftime('%Y-%m-%d'),
                    'symbol': opt['tradingsymbol'],
                    'ltp': ltp,
                    'days_left': days_left,
                    'lot_size': opt['lot_size'],
                    'moneyness': moneyness,
                    'current_price': current_price,
                    **greeks  # Unpack Greeks into the dictionary
                })
            except:
                continue
        
        return sorted(results, key=lambda x: x['days_left'])
        
    except Exception as e:
        print(f"Error: {e}")
        return []

def get_current_nifty():
    """Get current NIFTY price"""
    try:
        nifty_data = kite.ltp("NSE:NIFTY 50")
        return nifty_data["NSE:NIFTY 50"]["last_price"]
    except:
        return 0

def get_current_banknifty():
    """Get current BANKNIFTY price"""
    try:
        bn_data = kite.ltp("NSE:NIFTY BANK")
        return bn_data["NSE:NIFTY BANK"]["last_price"]
    except:
        return 0

def show_option_data(data, title="Option Data", show_greeks=True):
    """Display option data in a nice format with moneyness and Greeks"""
    if not data:
        print(f"❌ No {title.lower()} found")
        return
    
    print(f"\n🎯 {title}")
    if data and 'current_price' in data[0]:
        print(f"Current Price: ₹{data[0]['current_price']:,.2f}")
    
    # Check if Greeks data is available
    has_greeks = 'iv' in data[0] and show_greeks
    
    if has_greeks:
        print("-" * 140)
        print(f"{'Expiry':<12} {'Symbol':<22} {'LTP':<8} {'Days':<5} {'Moneyness':<12} {'IV':<6} {'Delta':<7} {'Gamma':<7} {'Theta':<7} {'Vega':<6}")
        print("-" * 140)
        
        for opt in data:
            moneyness = opt.get('moneyness', '')
            iv = opt.get('iv', 0) * 100  # Convert to percentage
            delta = opt.get('delta', 0)
            gamma = opt.get('gamma', 0)
            theta = opt.get('theta', 0)
            vega = opt.get('vega', 0)
            
            print(f"{opt['expiry']:<12} {opt['symbol']:<22} ₹{opt['ltp']:<7.2f} {opt['days_left']:<5} {moneyness:<12} {iv:<5.1f}% {delta:<6.3f} {gamma:<6.4f} {theta:<6.2f} {vega:<5.2f}")
    else:
        print("-" * 85)
        print(f"{'Expiry':<12} {'Symbol':<22} {'LTP':<8} {'Days':<5} {'Lot':<5} {'Moneyness':<15}")
        print("-" * 85)
        
        for opt in data:
            moneyness = opt.get('moneyness', '')
            print(f"{opt['expiry']:<12} {opt['symbol']:<22} ₹{opt['ltp']:<7.2f} {opt['days_left']:<5} {opt['lot_size']:<5} {moneyness:<15}")

def show_greeks_analysis(data, title="Greeks Analysis"):
    """Show detailed Greeks analysis"""
    if not data or 'iv' not in data[0]:
        print(f"❌ No Greeks data available")
        return
    
    print(f"\n📊 {title}")
    print("-" * 100)
    print(f"{'Symbol':<25} {'IV':<8} {'Delta':<8} {'Gamma':<8} {'Theta':<8} {'Vega':<8} {'Rho':<8}")
    print("-" * 100)
    
    for opt in data:
        iv = opt.get('iv', 0) * 100
        delta = opt.get('delta', 0)
        gamma = opt.get('gamma', 0)
        theta = opt.get('theta', 0)
        vega = opt.get('vega', 0)
        rho = opt.get('rho', 0)
        
        print(f"{opt['symbol']:<25} {iv:<7.1f}% {delta:<7.3f} {gamma:<7.4f} {theta:<7.2f} {vega:<7.2f} {rho:<7.2f}")
    
    # Greeks explanation
    print(f"\n💡 Greeks Explained:")
    print(f"   📈 Delta: Price change for ₹1 move in underlying (0-1 for calls, -1-0 for puts)")
    print(f"   🌊 Gamma: How much delta changes for ₹1 move in underlying")
    print(f"   ⏰ Theta: Daily time decay (money lost per day)")
    print(f"   💨 Vega: Price change for 1% volatility increase")
    print(f"   📊 IV: Implied Volatility (market's expected volatility)")
    print(f"   💰 Rho: Price change for 1% interest rate increase")

def get_option_matrix(strikes, option_type='CE', symbol='NIFTY', days_limit=7):
    """
    Get option data for multiple strikes with moneyness classification
    
    Args:
        strikes: List of strike prices
        option_type: 'CE' or 'PE'
        symbol: 'NIFTY' or 'BANKNIFTY'
        days_limit: Only show options expiring within this many days
    
    Returns:
        Dictionary with strike as key and option data as value
    """
    results = {}
    current_price = get_current_nifty() if symbol == 'NIFTY' else get_current_banknifty()
    
    print(f"\n📊 Option Matrix - {symbol} {option_type} (Current: ₹{current_price:,.2f})")
    print("-" * 80)
    print(f"{'Strike':<8} {'LTP':<10} {'Days':<6} {'Moneyness':<15} {'1SD':<8}")
    print("-" * 80)
    
    for strike in sorted(strikes):
        data = get_option_price(symbol, strike, option_type, days_limit)
        if data:
            nearest = data[0]  # Get nearest expiry
            std_dev = calculate_option_std_dev(current_price, nearest['days_left'])
            
            print(f"{strike:<8} ₹{nearest['ltp']:<9.2f} {nearest['days_left']:<6} {nearest['moneyness']:<15} ₹{std_dev:<7.0f}")
            results[strike] = data
        else:
            print(f"{strike:<8} {'N/A':<10} {'N/A':<6} {'N/A':<15} {'N/A':<8}")
    
    return results

# Example usage functions
def quick_nifty_ce(strike):
    """Quick NIFTY CE lookup"""
    return get_option_price('NIFTY', strike, 'CE')

def quick_nifty_pe(strike):
    """Quick NIFTY PE lookup"""
    return get_option_price('NIFTY', strike, 'PE')

def quick_banknifty_ce(strike):
    """Quick BANKNIFTY CE lookup"""
    return get_option_price('BANKNIFTY', strike, 'CE')

def quick_banknifty_pe(strike):
    """Quick BANKNIFTY PE lookup"""
    return get_option_price('BANKNIFTY', strike, 'PE')

def get_greeks_analysis(symbol, strikes, option_type='CE', days_limit=7):
    """
    Get comprehensive Greeks analysis for multiple strikes
    
    Args:
        symbol: 'NIFTY' or 'BANKNIFTY'
        strikes: List of strike prices
        option_type: 'CE' or 'PE'
        days_limit: Only show options expiring within this many days
    
    Returns:
        List of option data with Greeks for nearest expiry
    """
    results = []
    for strike in strikes:
        data = get_option_price(symbol, strike, option_type, days_limit, include_greeks=True)
        if data:
            results.append(data[0])  # Get nearest expiry
    
    return sorted(results, key=lambda x: x['strike'])

if __name__ == "__main__":
    print("📊 Quick Option Fetcher with ITM/OTM Classification")
    print("=" * 60)
    
    # Get current NIFTY
    current_nifty = get_current_nifty()
    print(f"Current NIFTY: ₹{current_nifty:,.2f}")
    
    # Calculate 1 and 2 standard deviation moves
    std_1d = calculate_option_std_dev(current_nifty, 7)  # 7 days for weekly
    std_2d = 2 * std_1d
    
    print(f"1 Standard Deviation: ₹{std_1d:.0f}")
    print(f"2 Standard Deviation: ₹{std_2d:.0f}")
    print(f"OTM Range (1SD): {current_nifty + std_1d:.0f} to {current_nifty + std_2d:.0f}")
    print(f"Far OTM (2SD+): {current_nifty + std_2d:.0f}+")
    
    # Example: Single strike with moneyness
    print("\n🔍 Example 1: Single Strike with Moneyness (26000 CE)")
    data_26000 = quick_nifty_ce(26000)
    show_option_data(data_26000, "NIFTY 26000 CE")
    
    # Example: Option Matrix - Multiple strikes with classification
    print("\n🔍 Example 2: Option Matrix with Moneyness Classification")
    strikes = [25600, 25800, 26000, 26200, 26400, 26600]
    matrix_data = get_option_matrix(strikes, 'CE', 'NIFTY', 7)
    
    # Example: ITM, ATM, OTM, Far OTM examples
    print(f"\n🔍 Example 3: Moneyness Examples (Current NIFTY: ₹{current_nifty:.0f})")
    
    # Generate strikes around current price
    atm_strike = round(current_nifty / 100) * 100  # Round to nearest 100
    itm_strike = atm_strike - 200  # 200 points ITM
    otm_strike = atm_strike + int(std_1d/2)  # Within 1SD
    far_otm_strike = atm_strike + int(std_1d * 1.5)  # Between 1-2SD
    
    example_strikes = [itm_strike, atm_strike, otm_strike, far_otm_strike]
    
    print("\nClassification Examples:")
    for strike in example_strikes:
        data = quick_nifty_ce(strike)
        if data:
            opt = data[0]
            distance = strike - current_nifty
            print(f"  {strike}: {opt['moneyness']} - ₹{opt['ltp']:.2f} ({distance:+.0f} points)")
    
    # Example: Both CE and PE with moneyness
    print(f"\n🔍 Example 4: CE & PE Comparison for {atm_strike} strike")
    ce_data = quick_nifty_ce(atm_strike)
    pe_data = quick_nifty_pe(atm_strike)
    
    if ce_data and pe_data:
        ce_opt = ce_data[0]
        pe_opt = pe_data[0]
        print(f"{atm_strike} CE: {ce_opt['moneyness']} - ₹{ce_opt['ltp']:>7.2f}")
        print(f"{atm_strike} PE: {pe_opt['moneyness']} - ₹{pe_opt['ltp']:>7.2f}")
    
    # Example: Greeks Analysis
    print(f"\n🔍 Example 5: Option Greeks Analysis")
    strikes_for_greeks = [25800, 26000, 26200]
    greeks_data = get_greeks_analysis('NIFTY', strikes_for_greeks, 'CE', 7)
    show_greeks_analysis(greeks_data, "NIFTY CE Greeks")
    
    print("\n💡 Enhanced Usage Examples:")
    print("  data = quick_nifty_ce(26000)           # Get 26000 CE with Greeks")
    print("  show_option_data(data, 'Title')        # Display with Greeks")
    print("  greeks = get_greeks_analysis('NIFTY', [26000, 26200], 'CE')  # Greeks analysis")
    print("  show_greeks_analysis(greeks, 'Greeks') # Detailed Greeks display")
    print("  std_move = calculate_option_std_dev(26000, 7)  # Calculate 1SD move")
    
    print("\n🎯 Moneyness Legend:")
    print("  🟢 ITM      - In The Money (high intrinsic value)")
    print("  🟡 ATM      - At The Money (near current price)")
    print("  🟠 OTM      - Out The Money (1 standard deviation)")
    print("  🔴 Far OTM  - Far Out The Money (2 standard deviations)")
    print("  🟣 Very Far OTM - Beyond 2 standard deviations")
    
    print("\n📊 Greeks Legend:")
    print("  📈 Delta: 0.5 = 50% price correlation with underlying")
    print("  🌊 Gamma: Higher = faster delta changes")
    print("  ⏰ Theta: Negative = losing money daily due to time decay")
    print("  💨 Vega: Higher = more sensitive to volatility changes")
    print("  📊 IV: >20% = high volatility, <15% = low volatility")