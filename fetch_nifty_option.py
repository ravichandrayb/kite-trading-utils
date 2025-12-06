#!/usr/bin/env python3
"""
Fetch weekly option price for NIFTY 26000 CE
"""

from kite_utils import get_strike_data, get_weekly_monthly_expiries

def get_nifty_26000_weekly_ce():
    """Get NIFTY 26000 CE weekly option prices"""
    
    print("🔍 Fetching NIFTY 26000 CE weekly option prices...")
    
    try:
        # Get weekly expiries for NIFTY
        print("📅 Getting weekly expiry dates...")
        expiries = get_weekly_monthly_expiries('NIFTY')
        weekly_expiries = expiries['weekly']
        
        if not weekly_expiries:
            print("❌ No weekly expiries found for NIFTY")
            return
        
        print(f"📊 Found {len(weekly_expiries)} weekly expiries: {weekly_expiries[:3]}...")
        
        # Get strike data for 26000
        print("💰 Fetching 26000 strike data...")
        strike_data = get_strike_data('NIFTY', 26000, limit_expiries=5)
        
        if strike_data['CE'].empty:
            print("❌ No call option data found for NIFTY 26000 strike")
            return
        
        # Filter for weekly expiries only
        ce_data = strike_data['CE']
        weekly_ce_data = ce_data[ce_data['expiry'].isin(weekly_expiries)]
        
        if weekly_ce_data.empty:
            print("❌ No weekly call options found for NIFTY 26000 strike")
            print("📋 Available expiries for 26000 strike:")
            print(ce_data[['expiry', 'symbol', 'ltp', 'days_to_expiry']].to_string(index=False))
            return
        
        # Display results
        print("\n" + "="*80)
        print("🎯 NIFTY 26000 CE WEEKLY OPTIONS")
        print("="*80)
        
        # Sort by expiry date
        weekly_ce_data = weekly_ce_data.sort_values('expiry')
        
        print(f"{'Expiry':<12} {'Symbol':<20} {'LTP':<8} {'Days':<6} {'Lot Size':<8}")
        print("-" * 80)
        
        for _, row in weekly_ce_data.iterrows():
            print(f"{row['expiry']:<12} {row['symbol']:<20} ₹{row['ltp']:<7.2f} {row['days_to_expiry']:<6} {row['lot_size']:<8}")
        
        # Highlight nearest expiry
        nearest_expiry = weekly_ce_data.iloc[0]
        print("\n" + "="*80)
        print("🔥 NEAREST WEEKLY EXPIRY:")
        print(f"   📅 Expiry: {nearest_expiry['expiry']}")
        print(f"   📈 Symbol: {nearest_expiry['symbol']}")
        print(f"   💵 Current Price: ₹{nearest_expiry['ltp']}")
        print(f"   ⏰ Days to Expiry: {nearest_expiry['days_to_expiry']}")
        print(f"   📦 Lot Size: {nearest_expiry['lot_size']}")
        print("="*80)
        
    except Exception as e:
        print(f"❌ Error fetching NIFTY option data: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    get_nifty_26000_weekly_ce()