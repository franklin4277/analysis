@echo off
cd /d "%~dp0"
python -m forex_analyzer.web_dashboard EURUSD H1 --host 0.0.0.0 --port 5001
