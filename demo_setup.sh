#!/bin/bash
# Demo Account Setup Script

echo "🎯 MT5 Demo Account Setup Checker"
echo "=================================="
echo ""

# Check if MT5 package is installed
echo "🔍 Checking MT5 Python package..."
if python3 -c "
try:
    import MetaTrader5 as mt5
    print('✅ MetaTrader5 package found')
    exit(0)
except ImportError:
    print('❌ MetaTrader5 package NOT found')
    exit(1)
"; then
    echo ""
else
    echo ""
    echo "📦 Install MetaTrader5 package:"
    echo "   pip install MetaTrader5"
    echo "   # or download from: https://www.mql5.com/en/docs/integration/python_metatrader5"
    echo ""
fi

echo "📋 Demo Account Setup Checklist:"
echo "================================"
echo ""
echo "1️⃣  Get Demo Account:"
echo "   • MetaQuotes (Official): https://www.metatrader5.com/en/terminal/start"
echo "   • Click 'Open Demo Account' and register"
echo "   • Goat Funded: https://goatfunded.com/"
echo "   • IC Markets: https://icmarkets.com/au/demo-trading-account"
echo "   • Pepperstone: https://pepperstone.com/en/client-area/demo-account"
echo "   • XM: https://xm.com/forex-demo-account"
echo ""
echo "2️⃣  Install MT5 Terminal:"
echo "   • Download from your broker"
echo "   • Install and launch MT5"
echo "   • Login with demo credentials"
echo ""
echo "3️⃣  Enable API Access:"
echo "   • Tools → Options → Expert Advisors"
echo "   • Check: Allow automated trading"
echo "   • Check: Allow DLL imports"
echo ""
echo "4️⃣  Test Connection:"
echo "   • Run: python3 test_mt5.py"
echo "   • Should show demo account info"
echo ""
echo "5️⃣  Start Dashboard:"
echo "   • Run: ./restart_dashboard.sh"
echo "   • Dashboard shows REAL market data (not synthetic)"
echo ""
echo "📖 Detailed instructions: cat DEMO_SETUP.md"
echo ""
echo "🔗 Popular Demo Brokers:"
echo "   • MetaQuotes (Official): https://www.metatrader5.com/en/terminal/start"
echo "   • IC Markets: https://icmarkets.com/"
echo "   • Pepperstone: https://pepperstone.com/"
echo "   • XM: https://xm.com/"
echo "   • FBS: https://fbs.com/"
echo ""
echo "❓ Need help? Check status:"
echo "   ./status.sh"