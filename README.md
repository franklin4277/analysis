# Forex MT5 Smart Money Analyzer

This package connects to MetaTrader 5 and analyzes forex symbols using a Smart Money Concepts workflow.

## 🚀 Quick Start

### Installation & Setup
```bash
# Run the automated installer
./install.sh

# Install MT5 package (for real market data)
./install_mt5.sh

# Start the web dashboard
./start_dashboard.sh

# Access at: http://localhost:5001
```

### Check MT5 Connection Status
```bash
python3 test_mt5.py
```

### For Live MT5 Data
See `MT5_SETUP.md` for complete instructions to connect to real MT5 data.

**Goat Funded Users**: Run `./goat_setup.sh` for quick setup instructions, or see `GOAT_FUNDED_SETUP.md` for detailed broker-specific setup.

**Demo Account Users**: Run `./demo_setup.sh` for demo account setup, or see `DEMO_SETUP.md` for instructions.

**MetaQuotes Demo**: Run `./metaquotes_demo.sh` for official MT5 demo setup, or see `METAQUOTES_DEMO.md`.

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

Strategy notes:
- Strictly allows trade signals only during the early London session window
- Requires VWAP, structure, momentum, liquidity, and acceptance/rejection alignment
- Focuses on high-quality A/B-grade signals only and rejects unclear conditions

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