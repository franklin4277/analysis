@echo off
taskkill /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq forex_dashboard*" /T /F >nul 2>nul
cd /d "%~dp0"
start "forex_dashboard" python -m forex_analyzer.web_dashboard EURUSD H1 --host 0.0.0.0 --port 5001
