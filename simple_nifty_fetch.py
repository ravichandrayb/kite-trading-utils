#!/usr/bin/env python3
"""
Simple script to fetch NIFTY 26000 CE weekly option prices
"""

import os
from dotenv import load_dotenv
from kiteconnect import KiteConnect
import pandas as pd
from datetime import datetime, date

# Load environment variables
load_dotenv()

def main():
    """Fetch NIFTY option data directly"""
    
    print("🔍 Fetching NIFTY 26000 CE weekly option prices...")
    
    # Get credentials from .env
    api_key = os.getenv('KITE_API_KEY')
    access_token = os.getenv('KITE_ACCESS_TOKEN')
    
    if not api_key or not access_token:
        print("❌ Missing API credentials in .env file")
        return
    
    print(f"✅ API Key: {api_key}")
    print(f"✅ Access Token: {access_token[:20]}...")
    
    try:
        # Initialize KiteConnect
        kite = KiteConnect(api_key=api_key)
        kite.set_access_token(access_token)
        
        # Test connection
        print("\n🔗 Testing connection...")
        profile = kite.profile()
        print(f"✅ Connected as: {profile['user_name']}")
        
        # Get NFO instruments
        print("\n📊 Loading NFO instruments...")
        instruments = kite.instruments("NFO")
        
        # Filter for NIFTY options
        nifty_options = [
            inst for inst in instruments 
            if (inst['name'] == 'NIFTY' and 
                inst['instrument_type'] in ['CE', 'PE'] and
                inst['strike'] == 26000)
        ]
        
        print(f"📋 Found {len(nifty_options)} NIFTY 26000 options")
        
        if not nifty_options:
            print("❌ No NIFTY 26000 options found")
            print("This could mean 26000 is not an available strike price")
            
            # Show available strikes around 26000
            nearby_strikes = [
                inst for inst in instruments 
                if (inst['name'] == 'NIFTY' and 
                    inst['instrument_type'] == 'CE' and
                    25500 <= inst['strike'] <= 26500)
            ]
            
            if nearby_strikes:
                available_strikes = sorted(list(set([inst['strike'] for inst in nearby_strikes])))
                print(f"\n📊 Available CE strikes near 26000: {available_strikes}")
            return
        
        # Classify expiries
        weekly_expiries = []
        monthly_expiries = []
        
        expiry_set = set()
        for inst in nifty_options:
            if inst['expiry']:
                expiry_set.add(inst['expiry'])
        
        for exp_date in sorted(expiry_set):
            if exp_date.weekday() == 3:  # Thursday
                next_week = exp_date + pd.Timedelta(days=7)
                if next_week.month != exp_date.month:
                    monthly_expiries.append(exp_date)
                else:
                    weekly_expiries.append(exp_date)
            else:
                monthly_expiries.append(exp_date)
        
        print(f"📅 Weekly expiries: {len(weekly_expiries)}")
        print(f"📅 Monthly expiries: {len(monthly_expiries)}")
        
        # Filter for weekly CE options
        weekly_ce_options = [
            inst for inst in nifty_options 
            if (inst['instrument_type'] == 'CE' and 
                inst['expiry'] in weekly_expiries)
        ]
        
        if not weekly_ce_options:
            print("❌ No weekly CE options found for 26000 strike")
            print("\n📋 All 26000 CE options:")
            ce_options = [inst for inst in nifty_options if inst['instrument_type'] == 'CE']
            for opt in ce_options[:10]:
                days_to_expiry = (opt['expiry'] - date.today()).days
                expiry_type = "Weekly" if opt['expiry'] in weekly_expiries else "Monthly"
                print(f"   {opt['expiry'].strftime('%Y-%m-%d')} | {opt['tradingsymbol']} | {days_to_expiry}d | {expiry_type}")
            return
        
        # Get LTP for weekly options
        print(f"\n💰 Getting live prices for {len(weekly_ce_options)} weekly CE options...")
        
        tokens = [f"NFO:{opt['instrument_token']}" for opt in weekly_ce_options]
        ltp_data = kite.ltp(tokens)
        
        # Display results
        print("\n" + "="*80)
        print("🎯 NIFTY 26000 CE WEEKLY OPTIONS")
        print("="*80)
        
        results = []
        for opt in weekly_ce_options:
            token_key = f"NFO:{opt['instrument_token']}"
            ltp = ltp_data.get(token_key, {}).get('last_price', 0)
            days_to_expiry = (opt['expiry'] - date.today()).days
            
            results.append({
                'expiry': opt['expiry'].strftime('%Y-%m-%d'),
                'symbol': opt['tradingsymbol'],
                'ltp': ltp,
                'days_to_expiry': days_to_expiry,
                'lot_size': opt['lot_size']
            })
        
        # Sort by expiry
        results.sort(key=lambda x: x['expiry'])
        
        print(f"{'Expiry':<12} {'Symbol':<25} {'LTP':<10} {'Days':<6} {'Lot Size':<8}")
        print("-" * 80)
        
        for result in results:
            days_color = "🔴" if result['days_to_expiry'] <= 1 else "🟡" if result['days_to_expiry'] <= 7 else "🟢"
            print(f"{result['expiry']:<12} {result['symbol']:<25} ₹{result['ltp']:<9.2f} {result['days_to_expiry']:<6} {result['lot_size']:<8}")
        
        if results:
            nearest = results[0]
            print("\n" + "="*80)
            print("🔥 NEAREST WEEKLY EXPIRY:")
            print(f"   📅 Expiry: {nearest['expiry']}")
            print(f"   📈 Symbol: {nearest['symbol']}")
            print(f"   💵 Premium: ₹{nearest['ltp']:,.2f}")
            print(f"   ⏰ Days Left: {nearest['days_to_expiry']}")
            print(f"   📦 Lot Size: {nearest['lot_size']}")
            print(f"   💰 Total Value: ₹{nearest['ltp'] * nearest['lot_size']:,.2f}")
            print("="*80)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()