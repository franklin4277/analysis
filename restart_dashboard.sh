#!/bin/bash
pkill -f "web_dashboard.py"
sleep 2
python3 "$(dirname "$0")/forex_analyzer/web_dashboard.py" EURUSD H1 --host 0.0.0.0 --port 5001
