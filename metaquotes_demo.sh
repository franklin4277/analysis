#!/bin/bash
# MetaQuotes Demo Account Quick Setup

echo "🚀 MetaQuotes Demo Account Setup"
echo "==============================="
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
    echo "📦 Install MetaTrader5 package first:"
    echo "   ./install_mt5.sh"
    echo ""
fi

echo "📋 MetaQuotes Demo Setup Checklist:"
echo "==================================="
echo ""
echo "1️⃣  Get Demo Account:"
echo "   • Visit: https://www.metatrader5.com/en/terminal/start"
echo "   • Click 'Open Demo Account'"
echo "   • Fill registration form"
echo "   • Check email for credentials"
echo ""
echo "2️⃣  Download MT5 Terminal:"
echo "   • From same page, download MT5"
echo "   • Install and launch"
echo ""
echo "3️⃣  Login to Demo:"
echo "   • File → Login to Trade Account"
echo "   • Login: [your demo number]"
echo "   • Password: [from email]"
echo "   • Server: MetaQuotes-Demo"
echo ""
echo "4️⃣  Enable API:"
echo "   • Tools → Options → Expert Advisors"
echo "   • Check: Allow automated trading"
echo "   • Check: Allow DLL imports"
echo ""
echo "5️⃣  Test Connection:"
echo "   • Run: python3 test_mt5.py"
echo "   • Should show MetaQuotes-Demo server"
echo ""
echo "6️⃣  Start Dashboard:"
echo "   • Run: ./restart_dashboard.sh"
echo "   • Visit: http://localhost:5001"
echo ""
echo "📖 Detailed guide: cat METAQUOTES_DEMO.md"
echo ""
echo "🔗 Direct Links:"
echo "   • Demo Registration: https://www.metatrader5.com/en/terminal/start"
echo "   • MT5 Download: https://www.metatrader5.com/en/download"
echo "   • Python Package: https://www.mql5.com/en/docs/integration/python_metatrader5"
echo ""
echo "❓ Need help?"
echo "   ./status.sh"