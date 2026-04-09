# Forex MT5 Analyzer

This package connects to MetaTrader 5 and analyzes forex symbols using a Smart Money Concepts workflow.

## MT5 Setup Requirements

Before using the analyzer, you need MetaTrader 5 installed and configured:

1. **Install MetaTrader 5**: Download and install MT5 from your broker's website or the official MetaQuotes site.

2. **Launch MT5 Terminal**: Start the MT5 terminal application.

3. **Login to Account**: 
   - Open MT5 and login to your demo or live trading account
   - Ensure the account is connected (green status in bottom-right corner)

4. **Enable Automation API** (if required):
   - In MT5, go to Tools → Options → Expert Advisors
   - Check "Allow automated trading" and "Allow DLL imports"
   - For alerts: Configure email settings in Tools → Options → Email if using `--mt5-mail`

5. **Keep MT5 Running**: The analyzer connects to your running MT5 instance, so keep the terminal open while using the tool.

## Features
- session detection for Asian, London, and New York sessions
- Asian session volume profile with VAH / VAL / POC and value-area position
- VWAP bias and market structure alignment
- momentum quality filtering and strict London session timing
- ranked liquidity zones: Asian high/low, equal levels, previous session highs/lows, minor swings
- POC behavior detection for first-touch support/resistance reactions
- three setup types: Liquidity Sweep Reversal, POC Pullback Continuation, VAH/VAL Break
- strict A/B/C grading and no-trade behavior when confluence is weak

Usage:

```bash
python forex_analyzer/mt5_analyzer.py EURUSD H1 --bars 300
python forex_analyzer/mt5_analyzer.py EURUSD H1 --notify-b --alert-log alerts.log
python forex_analyzer/mt5_analyzer.py EURUSD H1 --mt5-notify
python forex_analyzer/mt5_analyzer.py EURUSD H1 --mt5-mail
python forex_analyzer/live_dashboard.py EURUSD H1 --interval 30
```

Alert options:
- `--notify-b` : also send B-grade alerts
- `--alert-log <file>` : append alert messages to a log file
- `--mt5-notify` : send alert as an MT5 push notification
- `--mt5-mail` : send alert as MT5 email when terminal email is configured

Live dashboard options:
- `--interval <seconds>` : refresh interval for the dashboard
- `--max-refresh <count>` : stop after a fixed number of refresh cycles

Web dashboard:
- Interactive real-time visualization of signals and price action
- Live monitoring with WebSocket updates
- Chart display with key levels (VAH, VAL, POC, Asian highs/lows)
- Backtest results visualization
- Remote access from any web browser

```bash
python forex_analyzer/web_dashboard.py EURUSD H1 --port 8080
python forex_analyzer/web_dashboard.py GBPUSD H4 --host 0.0.0.0 --port 5000
```

Backtest options:
- `--backtest` : scan historical London session bars and summarize setups
- `--retrain-after-backtest` : after backtest, automatically train ML model and regrade with updated model
- `--train-model` : train an ML model from backtest outcomes and save it to disk
- `--predict-model <path>` : load a trained model and apply ML grading to live signals

Backtest reports:
- total A/B/C signals
- evaluated win/loss outcomes for the prediction window
- win rate and average risk/reward ratio
- validation accuracy when training a model

## Potential Enhancements

The analyzer is quite comprehensive, but here are some additional features you could consider:

### 1. **Web Dashboard** 
Replace the CLI dashboard with a web interface using Flask/Django for better visualization and remote access.

### 2. **Advanced ML Features**
- Hyperparameter tuning for the ML model
- Feature importance analysis to understand what factors matter most
- Ensemble models (combine multiple ML algorithms)
- Model validation metrics beyond accuracy (precision, recall, F1-score)

### 3. **Risk Management**
- Position sizing calculator based on account balance and risk percentage
- Maximum drawdown tracking in backtests
- Risk/reward optimization

### 4. **Multi-Timeframe Analysis**
- Analyze multiple timeframes simultaneously (H1, H4, D1)
- Higher timeframe bias confirmation

### 5. **Performance Analytics**
- Sharpe ratio, Sortino ratio calculations
- Monthly/weekly performance breakdowns
- Trade frequency and holding time analysis

### 6. **Data Export**
- Export backtest results to CSV/Excel
- JSON API for integration with other tools
- Chart data export for external plotting

### 7. **Configuration System**
- YAML/JSON config files for customizable parameters
- Save/load different strategy configurations

### 8. **Automated Trading Bridge**
- MT5 Expert Advisor (EA) that can execute signals automatically
- Risk management integration with MT5

### 9. **News/Event Filter**
- Integration with economic calendar APIs
- Avoid signals during high-impact news events

### 10. **Multi-Asset Portfolio**
- Analyze multiple currency pairs simultaneously
- Portfolio-level risk management

Would you like me to implement any of these enhancements? I'd recommend starting with the **Web Dashboard** or **Advanced ML Features** as they would provide immediate visual improvements to your workflow.

**Connection Issues:**
- Ensure MT5 is running and logged into an account
- Check that your account has market data access for the requested symbol
- Try restarting MT5 if connection fails

**No Data Loaded:**
- Verify the symbol exists in your MT5 market watch
- Check timeframe availability for the symbol
- Ensure you have sufficient historical data

**Alert Issues:**
- For `--mt5-notify`: Works with MT5 mobile app notifications
- For `--mt5-mail`: Configure SMTP settings in MT5 Tools → Options → Email
- Check MT5 logs for any error messages

Requirements:
- MetaTrader 5 terminal installed and running
- `MetaTrader5`, `pandas`, `numpy`

If you want to use a different timeframe, pass `M15`, `M30`, `H4`, or `D1`.
