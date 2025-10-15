#!/usr/bin/env python3
"""
Minimal automated token generation script.

Usage: python simple_test.py

It will:
- Capture the request token automatically via a local callback
- Exchange it for an access (and optional refresh) token
- Save tokens into the current directory .env file (ACCESS_TOKEN & KITE_ACCESS_TOKEN)
- Require no user interaction
"""

from kite_utils import generate_access_token_automated

def main():
    # Single required print statement
    print("Retrieving request token, generating access token, and saving it to .env (no user intervention needed)...")
    # Perform automated flow (no extra prints here)
    generate_access_token_automated()

if __name__ == "__main__":
    main()
