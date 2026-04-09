#!/bin/bash
cd "$(dirname "$0")"
python3 forex_analyzer/web_dashboard.py EURUSD H1 --host 0.0.0.0 --port 5001
