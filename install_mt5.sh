#!/bin/bash
# Quick MT5 Package Installer

echo "📦 Installing MetaTrader5 Python Package"
echo "========================================"
echo ""

echo "🔍 Checking current Python version..."
python3 --version

echo ""
echo "📥 Installing MetaTrader5 package..."
echo "This may take a few moments..."
echo ""

if pip install MetaTrader5 2>/dev/null; then
    echo ""
    echo "✅ MetaTrader5 package installed successfully!"
    echo ""
    echo "🧪 Testing installation..."
    if python3 -c "
try:
    import MetaTrader5 as mt5
    print('✅ Import successful!')
    print('📊 MT5 version:', mt5.__version__ if hasattr(mt5, '__version__') else 'Available')
except Exception as e:
    print('❌ Import failed:', e)
    exit(1)
"; then
        echo ""
        echo "🎯 Next steps:"
        echo "1. Get a demo account from a broker (see ./demo_setup.sh)"
        echo "2. Install MT5 terminal and login"
        echo "3. Run: python3 test_mt5.py"
        echo "4. Start dashboard: ./restart_dashboard.sh"
    else
        echo ""
        echo "❌ Package installed but import failed"
        echo "Try downloading from: https://www.mql5.com/en/docs/integration/python_metatrader5"
    fi
else
    echo ""
    echo "❌ Standard pip install failed (expected)"
    echo ""
    echo "📥 Manual Installation Required:"
    echo "================================="
    echo ""
    echo "1️⃣  Visit: https://www.mql5.com/en/docs/integration/python_metatrader5"
    echo "2️⃣  Download the MetaTrader5 .whl file for your Python version"
    echo "3️⃣  Install: pip install /path/to/MetaTrader5-5.x.x.whl"
    echo ""
    echo "💡 For demo accounts, download the standard MetaQuotes package"
    echo "   It works with ALL brokers (IC Markets, Pepperstone, XM, etc.)"
    echo ""
    echo "🔍 Your Python version: $(python3 --version)"
    echo "   Make sure to download the matching .whl file!"
fi