#!/bin/bash
pkill -f "forex_analyzer.web_dashboard"
sleep 2
cd "$(dirname "$0")"
python3 -m forex_analyzer.web_dashboard EURUSD H1 --host 0.0.0.0 --port 5001
