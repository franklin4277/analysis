#!/bin/bash
# Complete Installation & Setup Script for Forex Analyzer Web Dashboard

set -e

echo "======================================================"
echo "  Forex MT5 Smart Money Analyzer - Installation"
echo "======================================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check Python version
echo -e "${YELLOW}[1/7]${NC} Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓${NC} Python $python_version found"

# Install dependencies
echo ""
echo -e "${YELLOW}[2/7]${NC} Installing Python dependencies..."
pip install --upgrade pip >/dev/null 2>&1
pip install -q flask flask-socketio python-socketio pandas numpy scikit-learn joblib
echo -e "${GREEN}✓${NC} Dependencies installed"

# Create required directories
echo ""
echo -e "${YELLOW}[3/7]${NC} Creating application structure..."
mkdir -p forex_analyzer/logs
mkdir -p forex_analyzer/models
mkdir -p forex_analyzer/data
echo -e "${GREEN}✓${NC} Directories created"

# Create configuration file
echo ""
echo -e "${YELLOW}[4/7]${NC} Creating configuration..."
cat > forex_analyzer/config.py << 'EOF'
"""Configuration for Forex Analyzer Web Dashboard."""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent.parent

# Application settings
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
SECRET_KEY = os.getenv('SECRET_KEY', 'forex-analyzer-dev-key')

# Flask settings
FLASK_ENV = os.getenv('FLASK_ENV', 'production')
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', 5001))

# Analyzer settings
SYMBOL = os.getenv('SYMBOL', 'EURUSD')
TIMEFRAME = os.getenv('TIMEFRAME', 'H1')
BARS = int(os.getenv('BARS', 300))

# Data paths
LOG_DIR = BASE_DIR / 'forex_analyzer' / 'logs'
MODEL_DIR = BASE_DIR / 'forex_analyzer' / 'models'
DATA_DIR = BASE_DIR / 'forex_analyzer' / 'data'

# Ensure directories exist
LOG_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# MT5 settings
MT5_LOGIN = os.getenv('MT5_LOGIN', '')
MT5_PASSWORD = os.getenv('MT5_PASSWORD', '')
MT5_SERVER = os.getenv('MT5_SERVER', '')
EOF
echo -e "${GREEN}✓${NC} Configuration created"

# Create systemd service file
echo ""
echo -e "${YELLOW}[5/7]${NC} Creating systemd service..."
cat > forex_analyzer.service << 'EOF'
[Unit]
Description=Forex MT5 Smart Money Analyzer Web Dashboard
After=network.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/workspaces/analysis
ExecStart=/usr/bin/python3 /workspaces/analysis/forex_analyzer/web_dashboard.py EURUSD H1 --host 0.0.0.0 --port 5001
Restart=on-failure
RestartSec=10
StandardOutput=append:/workspaces/analysis/forex_analyzer/logs/dashboard.log
StandardError=append:/workspaces/analysis/forex_analyzer/logs/dashboard.log

[Install]
WantedBy=multi-user.target
EOF
echo -e "${GREEN}✓${NC} Service file created"

# Create startup script
echo ""
echo -e "${YELLOW}[6/7]${NC} Creating startup scripts..."
cat > start_dashboard.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
python3 forex_analyzer/web_dashboard.py EURUSD H1 --host 0.0.0.0 --port 5001
EOF
chmod +x start_dashboard.sh

cat > stop_dashboard.sh << 'EOF'
#!/bin/bash
pkill -f "web_dashboard.py"
echo "Dashboard stopped"
EOF
chmod +x stop_dashboard.sh

cat > restart_dashboard.sh << 'EOF'
#!/bin/bash
pkill -f "web_dashboard.py"
sleep 2
python3 "$(dirname "$0")/forex_analyzer/web_dashboard.py" EURUSD H1 --host 0.0.0.0 --port 5001
EOF
chmod +x restart_dashboard.sh
echo -e "${GREEN}✓${NC} Startup scripts created"

# Verify installation
echo ""
echo -e "${YELLOW}[7/7]${NC} Verifying installation..."
python3 -c "
import sys
try:
    import flask
    import flask_socketio
    import pandas
    import numpy
    import sklearn
    print('✓ All Python packages verified')
except ImportError as e:
    print(f'✗ Missing package: {e}')
    sys.exit(1)
" || exit 1

echo -e "${GREEN}✓${NC} Installation verified"

echo ""
echo "======================================================"
echo -e "${GREEN}Installation Complete!${NC}"
echo "======================================================"
echo ""
echo "📊 Starting the Forex Analyzer Web Dashboard..."
echo ""
echo "🌐 Access the dashboard at:"
echo "   • http://localhost:5001"
echo "   • http://127.0.0.1:5001"
echo ""
echo "📋 Available commands:"
echo "   • ./start_dashboard.sh     - Start the dashboard"
echo "   • ./stop_dashboard.sh      - Stop the dashboard"
echo "   • ./restart_dashboard.sh   - Restart the dashboard"
echo ""
echo "🔧 Configuration:"
echo "   Edit .env file to customize:"
echo "   • SYMBOL - Trading symbol (default: EURUSD)"
echo "   • TIMEFRAME - Candle timeframe (default: H1)"
echo "   • PORT - Web port (default: 5001)"
echo ""
echo "⚠️  For live MT5 data:"
echo "   1. Install MetaTrader 5"
echo "   2. Install MetaTrader5 Python package"
echo "   3. Run MT5 and login"
echo "   4. Restart the dashboard"
echo ""