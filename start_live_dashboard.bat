@echo off
cd /d "%~dp0"
start "forex_cli_dashboard" python -m forex_analyzer.live_dashboard EURUSD H1
