@echo off
echo ==========================================
echo   Forex MT5 Smart Money Analyzer Status
echo ==========================================
echo.
echo Checking dashboard status...
tasklist /v | findstr /i "forex_dashboard" >nul
if %errorlevel%==0 (
  echo Dashboard window is RUNNING
) else (
  echo Dashboard window is NOT running
)
echo.
echo Checking MT5 connection...
python -c "import MetaTrader5 as mt5; ok=mt5.initialize(); print('MT5 CONNECTED' if ok else f'MT5 ERROR: {mt5.last_error()}'); mt5.shutdown() if ok else None"
echo.
echo Signal log summary file:
if exist forex_analyzer\data\live_signals.csv (
  echo   forex_analyzer\data\live_signals.csv
) else (
  echo   No CSV export yet
)
