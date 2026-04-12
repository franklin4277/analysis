@echo off
for /f "tokens=2" %%i in ('tasklist /v ^| findstr /i "forex_cli_dashboard"') do taskkill /PID %%i /T /F >nul 2>nul
echo Live CLI dashboard stopped
