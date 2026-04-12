@echo off
echo ==========================================
echo   Forex MT5 CLI Dashboard Status
echo ==========================================
echo.
tasklist /v | findstr /i "forex_cli_dashboard" >nul
if %errorlevel%==0 (
  echo CLI dashboard is RUNNING
) else (
  echo CLI dashboard is NOT running
)
