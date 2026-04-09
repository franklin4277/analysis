#!/bin/bash
# Forex Analyzer Status Check

echo "=========================================="
echo "  Forex MT5 Smart Money Analyzer Status"
echo "=========================================="
echo ""

# Check if dashboard is running
echo "🔍 Checking dashboard status..."
if pgrep -f "web_dashboard.py" > /dev/null; then
    echo "✅ Dashboard is RUNNING"
    # Get the port
    PORT=$(ps aux | grep "web_dashboard.py" | grep -o "port [0-9]*" | awk '{print $2}' | head -1)
    if [ ! -z "$PORT" ]; then
        echo "🌐 Access at: http://localhost:$PORT"
    fi
else
    echo "❌ Dashboard is NOT running"
    echo "   Start with: ./start_dashboard.sh"
fi
echo ""

# Check MT5 connection
echo "🔗 Checking MT5 connection..."
python3 -c "
try:
    import MetaTrader5 as mt5
    if mt5.initialize():
        account = mt5.account_info()
        if account:
            print('✅ MT5 CONNECTED - Live Mode Available')
            print(f'   Account: {account.login} ({account.server})')
        else:
            print('⚠️  MT5 Connected but no account (login required)')
        mt5.shutdown()
    else:
        print('❌ MT5 connection failed')
except ImportError:
    print('❌ MT5 Python package not installed - Demo Mode Only')
"
echo ""

# Check recent logs
echo "📋 Recent dashboard activity:"
if [ -f "forex_analyzer/logs/dashboard.log" ]; then
    tail -5 forex_analyzer/logs/dashboard.log | while read line; do
        echo "   $line"
    done
else
    echo "   No logs available yet"
fi
echo ""

echo "📖 For help:"
echo "   • Installation: cat INSTALLATION.md"
echo "   • MT5 Setup: cat MT5_SETUP.md"
echo "   • Commands: cat README.md"
echo ""

echo "=========================================="