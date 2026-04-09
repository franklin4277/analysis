#!/usr/bin/env python3
"""Test MT5 connection and display current status."""

try:
    import MetaTrader5 as mt5
    print('✅ MetaTrader5 Python package is installed')

    if mt5.initialize():
        print('✅ MT5 connection successful!')
        account = mt5.account_info()
        if account:
            print(f'📊 Account: {account.login} ({account.server})')
            print(f'💰 Balance: ${account.balance:.2f}')
            print(f'📈 Leverage: {account.leverage}')

            # Get current EURUSD price
            symbol = "EURUSD"
            tick = mt5.symbol_info_tick(symbol)
            if tick:
                print(f'💹 EURUSD Bid: {tick.bid:.5f}, Ask: {tick.ask:.5f}')
                print(f'📊 Spread: {tick.ask - tick.bid:.5f} pips')
            else:
                print('❌ Could not get EURUSD price data')
        else:
            print('⚠️  MT5 connected but no account info (not logged in?)')
        mt5.shutdown()
    else:
        error = mt5.last_error()
        print(f'❌ MT5 connection failed: {error}')

except ImportError:
    print('❌ MetaTrader5 Python package not installed')
    print('📦 Install with: pip install MetaTrader5')
    print('   (Get it from your broker or MetaQuotes)')