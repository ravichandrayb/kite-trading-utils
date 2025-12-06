#!/usr/bin/env python3
"""
Get current price for NIFTY 26000 CE weekly option
"""

import os
from dotenv import load_dotenv
from kiteconnect import KiteConnect

# Load environment variables
load_dotenv()

def main():
    """Get NIFTY 26000 CE price"""
    
    print("💰 Getting NIFTY 26000 CE weekly option price...")
    
    # Get credentials
    api_key = os.getenv('KITE_API_KEY')
    access_token = os.getenv('KITE_ACCESS_TOKEN')
    
    try:
        # Initialize KiteConnect
        kite = KiteConnect(api_key=api_key)
        kite.set_access_token(access_token)
        
        # Get current NIFTY price for context
        nifty_ltp = kite.ltp("NSE:NIFTY 50")
        current_nifty = nifty_ltp["NSE:NIFTY 50"]["last_price"]
        
        # Get NFO instruments for the specific option
        print("📊 Finding 26000 CE option...")
        instruments = kite.instruments("NFO")
        
        # Find the Dec 9 expiry 26000 CE
        target_option = None
        for inst in instruments:
            if (inst['name'] == 'NIFTY' and 
                inst['instrument_type'] == 'CE' and
                inst['strike'] == 26000 and
                inst['expiry'].strftime('%Y-%m-%d') == '2025-12-09'):
                target_option = inst
                break
        
        if not target_option:
            print("❌ NIFTY 26000 CE option not found for Dec 9 expiry")
            return
        
        # Try to get live price using quote
        try:
            symbol = f"NFO:{target_option['tradingsymbol']}"
            print(f"📍 Symbol: {symbol}")
            quote_data = kite.quote([symbol])
            
            if symbol in quote_data:
                quote = quote_data[symbol]
                ltp = quote['last_price']
                print(f"✅ Got price from quote: ₹{ltp}")
            else:
                print(f"❌ Could not get quote for {symbol}")
                # Try with instrument token
                token = f"NFO:{target_option['instrument_token']}"
                print(f"📍 Trying with token: {token}")
                ltp_data = kite.ltp([token])
                if token in ltp_data:
                    ltp = ltp_data[token]['last_price']
                    print(f"✅ Got price from LTP: ₹{ltp}")
                else:
                    print("❌ Could not get price")
                    ltp = 0
        except Exception as e:
            print(f"❌ Error getting price: {e}")
            ltp = 0
        
        # Calculate metrics
        days_to_expiry = 3  # As shown earlier
        distance_from_spot = 26000 - current_nifty
        
        print("\n" + "="*60)
        print("🎯 NIFTY 26000 CE WEEKLY OPTION")
        print("="*60)
        print(f"📅 Expiry Date: 2025-12-09 (Weekly)")
        print(f"📈 Trading Symbol: {target_option['tradingsymbol']}")
        print(f"💵 Current Premium: ₹{ltp:,.2f}")
        print(f"⏰ Days to Expiry: {days_to_expiry} days")
        print(f"📦 Lot Size: {target_option['lot_size']} shares")
        print(f"💰 Total Contract Value: ₹{ltp * target_option['lot_size']:,.2f}")
        print("\n📊 Market Context:")
        print(f"   Current NIFTY: ₹{current_nifty:,.2f}")
        print(f"   Strike Price: ₹26,000")
        print(f"   Distance: {distance_from_spot:+.0f} points")
        if distance_from_spot > 0:
            print(f"   Status: OTM (Out of the Money)")
        elif distance_from_spot < 0:
            print(f"   Status: ITM (In the Money)")
        else:
            print(f"   Status: ATM (At the Money)")
        print("="*60)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()