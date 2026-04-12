@echo off
cd /d "%~dp0"
set "SYMBOL=%~1"
set "TIMEFRAME=%~2"
set "SETUP_FOCUS=%~3"

if "%SYMBOL%"=="" set "SYMBOL=EURUSD"
if "%TIMEFRAME%"=="" set "TIMEFRAME=M15"

if "%SETUP_FOCUS%"=="" (
    python -m forex_analyzer.mt5_analyzer %SYMBOL% %TIMEFRAME% --backtest --backtest-days 30 --min-rr 2.0 --fixed-pip-geometry
) else (
    python -m forex_analyzer.mt5_analyzer %SYMBOL% %TIMEFRAME% --backtest --backtest-days 30 --min-rr 2.0 --fixed-pip-geometry --setup-focus "%SETUP_FOCUS%"
)
