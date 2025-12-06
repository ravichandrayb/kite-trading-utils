#!/usr/bin/env python3
"""
Generate token and fetch NIFTY 26000 CE weekly option prices
"""

from kite_utils import generate_access_token_automated, get_strike_data, get_weekly_monthly_expiries

def main():
    """Generate token and fetch NIFTY option data"""
    
    print("🔑 Step 1: Generating access token...")
    print("=" * 60)
    
    try:
        # Generate access token automatically
        access_token, refresh_token = generate_access_token_automated()
        
        if not access_token:
            print("❌ Failed to generate access token")
            print("Please check your .env file has KITE_API_KEY and KITE_API_SECRET")
            return
        
        print("✅ Access token generated successfully!")
        
    except Exception as e:
        print(f"❌ Token generation failed: {e}")
        return
    
    print("\n🔍 Step 2: Fetching NIFTY 26000 CE weekly option prices...")
    print("=" * 60)
    
    try:
        # Get weekly expiries for NIFTY
        print("📅 Getting weekly expiry dates...")
        expiries = get_weekly_monthly_expiries('NIFTY')
        weekly_expiries = expiries['weekly']
        
        if not weekly_expiries:
            print("❌ No weekly expiries found for NIFTY")
            return
        
        print(f"📊 Found {len(weekly_expiries)} weekly expiries")
        print(f"Next few weekly expiries: {weekly_expiries[:3]}")
        
        # Get strike data for 26000
        print("\n💰 Fetching 26000 strike data...")
        strike_data = get_strike_data('NIFTY', 26000, limit_expiries=10)
        
        if strike_data['CE'].empty:
            print("❌ No call option data found for NIFTY 26000 strike")
            print("This could mean:")
            print("  • 26000 strike is not available")
            print("  • All 26000 strikes have expired")
            print("  • Check if NIFTY is trading around this level")
            return
        
        # Filter for weekly expiries only
        ce_data = strike_data['CE']
        weekly_ce_data = ce_data[ce_data['expiry'].isin(weekly_expiries)]
        
        print(f"\n📋 Available 26000 CE options: {len(ce_data)}")
        print(f"🗓️  Weekly 26000 CE options: {len(weekly_ce_data)}")
        
        if weekly_ce_data.empty:
            print("\n⚠️  No weekly call options found for NIFTY 26000 strike")
            print("\n📋 All available expiries for 26000 CE:")
            if not ce_data.empty:
                print(ce_data[['expiry', 'symbol', 'ltp', 'days_to_expiry']].to_string(index=False))
            else:
                print("No 26000 CE options found at all")
            return
        
        # Display results
        print("\n" + "="*80)
        print("🎯 NIFTY 26000 CE WEEKLY OPTIONS")
        print("="*80)
        
        # Sort by expiry date
        weekly_ce_data = weekly_ce_data.sort_values('expiry')
        
        for _, row in weekly_ce_data.iterrows():
            days_color = "🔴" if row['days_to_expiry'] <= 1 else "🟡" if row['days_to_expiry'] <= 7 else "🟢"
            print(f"{days_color} {row['expiry']} | {row['symbol']:<20} | ₹{row['ltp']:>8.2f} | {row['days_to_expiry']:>3}d | Lot:{row['lot_size']}")
        
        # Highlight nearest expiry
        nearest_expiry = weekly_ce_data.iloc[0]
        print("\n" + "="*80)
        print("🔥 NEAREST WEEKLY EXPIRY DETAILS:")
        print(f"   📅 Expiry Date: {nearest_expiry['expiry']}")
        print(f"   📈 Trading Symbol: {nearest_expiry['symbol']}")
        print(f"   💵 Current Premium: ₹{nearest_expiry['ltp']:,.2f}")
        print(f"   ⏰ Days to Expiry: {nearest_expiry['days_to_expiry']} days")
        print(f"   📦 Lot Size: {nearest_expiry['lot_size']} shares")
        print(f"   💰 Contract Value: ₹{nearest_expiry['ltp'] * nearest_expiry['lot_size']:,.2f}")
        print("="*80)
        
    except Exception as e:
        print(f"❌ Error fetching NIFTY option data: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()