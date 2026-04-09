#!/bin/bash
# Goat Funded MT5 Quick Setup Script

echo "🐐 Goat Funded MT5 Setup for Forex Analyzer"
echo "=========================================="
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
    echo "📦 Please install MetaTrader5 package:"
    echo "   1. Visit: https://www.mql5.com/en/docs/integration/python_metatrader5"
    echo "   2. Download MetaTrader5-5.x.x.whl"
    echo "   3. Run: pip install MetaTrader5-5.x.x.whl"
    echo ""
fi

echo ""
echo "📋 Goat Funded MT5 Setup Checklist:"
echo "=================================="
echo ""
echo "1️⃣  MT5 Terminal Setup:"
echo "   • Download MT5 from: https://goatfunded.com/"
echo "   • Install and launch MT5"
echo "   • Login with your Goat Funded account"
echo ""
echo "2️⃣  API Permissions:"
echo "   • In MT5: Tools → Options → Expert Advisors"
echo "   • Check: Allow automated trading"
echo "   • Check: Allow DLL imports"
echo ""
echo "3️⃣  Test Connection:"
echo "   • Run: python3 test_mt5.py"
echo "   • Should show your Goat Funded account"
echo ""
echo "4️⃣  Start Dashboard:"
echo "   • Run: ./restart_dashboard.sh"
echo "   • Visit: http://localhost:5001"
echo ""
echo "📖 Detailed instructions: cat GOAT_FUNDED_SETUP.md"
echo ""
echo "🔗 Useful Links:"
echo "   • Goat Funded: https://goatfunded.com/"
echo "   • MT5 Python: https://www.mql5.com/en/docs/integration/python_metatrader5"
echo ""
echo "❓ Need help? Check the status:"
echo "   ./status.sh"