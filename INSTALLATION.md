# Forex MT5 Smart Money Analyzer - Installation & Setup Guide

## ✅ Installation Complete!

Your Forex Smart Money Analyzer web dashboard has been successfully installed and is now running.

---

## 🚀 Quick Start

### Access the Dashboard

**Local Machine:**
```
http://localhost:5001
http://127.0.0.1:5001
```

**Network Access:**
```
http://10.0.4.106:5001
```

---

## 📋 Available Commands

### Start the Dashboard
```bash
./start_dashboard.sh
```

### Stop the Dashboard
```bash
./stop_dashboard.sh
```

### Restart the Dashboard
```bash
./restart_dashboard.sh
```

### View Logs
```bash
tail -f forex_analyzer/logs/dashboard.log
```

---

## 🎯 Dashboard Features

### Current Status: ⚠️ Demo Mode
The dashboard is running in **demo mode** because MT5 is not installed. This provides:
- ✅ Full UI/UX experience
- ✅ Sample trading signals
- ✅ Demo price charts
- ✅ Test backtest visualization

### To Enable Live MT5 Data:
1. **Install MetaTrader 5**
   - Download from your broker's website
   - Install on your system

2. **Install MT5 Python Package**
   ```bash
   pip install MetaTrader5
   ```

3. **Configure MT5 Login** (Optional)
   - Create `.env` file:
   ```bash
   cat > .env << 'EOF'
   MT5_LOGIN=your_login
   MT5_PASSWORD=your_password
   MT5_SERVER=your_server
   SYMBOL=EURUSD
   TIMEFRAME=H1
   PORT=5001
   EOF
   ```

4. **Run MT5 and Login**
   - Launch the MT5 terminal
   - Login to your trading account
   - Keep MT5 running while using the analyzer

5. **Restart Dashboard**
   ```bash
   ./restart_dashboard.sh
   ```

---

## 🔧 Configuration

### Default Settings
```
Symbol: EURUSD
Timeframe: H1 (1 Hour)
Port: 5001
Host: 0.0.0.0 (all interfaces)
```

### Customize Settings
Edit `forex_analyzer/config.py` or create `.env` file:
```bash
# .env example
SYMBOL=GBPUSD
TIMEFRAME=H4
PORT=8000
DEBUG=False
FLASK_ENV=production
```

Then restart:
```bash
./restart_dashboard.sh
```

---

## 📊 Dashboard Interface

### Main Panel
- **Signal Status** - Current grade (A/B/C)
- **Setup Type** - Liquidity Sweep, POC Pullback, etc.
- **Bias** - Bullish/Bearish direction
- **Entry Zone** - Price area for entry
- **Stop Loss** - Risk management level

### Chart Panel
- Interactive price chart (last 100 candles)
- Key support/resistance levels
- Volume data
- Session markers

### Controls
- **Refresh Signal** - Manual update
- **Start Monitoring** - Real-time updates every 30 seconds
- **Stop Monitoring** - Pause updates
- **Load Backtest** - Historical performance

---

## 🔒 Production Deployment

### Option 1: Systemd Service (Linux)
```bash
# Copy service file
sudo cp forex_analyzer.service /etc/systemd/system/

# Edit user in service file
sudo nano /etc/systemd/system/forex_analyzer.service
# Change: User=$USER to your username

# Enable and start
sudo systemctl enable forex_analyzer
sudo systemctl start forex_analyzer

# Monitor
sudo systemctl status forex_analyzer
sudo journalctl -u forex_analyzer -f
```

### Option 2: Docker Deployment
```bash
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Option 3: Screen/tmux (Simple)
```bash
# Using screen
screen -S forex_analyzer
./start_dashboard.sh
# Press Ctrl+A then D to detach

# Reattach later
screen -r forex_analyzer
```

---

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Find and kill process using port 5001
sudo lsof -i :5001
# Kill it
kill -9 <PID>

# Or use a different port
python3 forex_analyzer/web_dashboard.py EURUSD H1 --port 8000
```

### Dashboard Not Responding
```bash
# Restart the service
./restart_dashboard.sh

# Check logs
tail -f forex_analyzer/logs/dashboard.log
```

### MT5 Connection Issues
1. Ensure MT5 is installed and running
2. Login to your trading account
3. Verify account credentials are correct
4. Check `.env` file configuration
5. Restart the dashboard

### Chart Data Not Loading
- Refresh the page (F5)
- Click "Refresh Signal" button
- Check browser console (F12) for errors

---

## 📈 Using the Analyzer

### Live Trading Workflow
1. Start the dashboard: `./start_dashboard.sh`
2. Access at `http://localhost:5001`
3. Enable monitoring: Click "Start Monitoring"
4. Watch real-time signals update
5. Check key levels and entry zones
6. Use recommended stops and targets

### Backtesting Workflow
1. Open dashboard
2. Click "Load Backtest"
3. View performance metrics:
   - Total signals analyzed
   - Win rate percentage
   - Average risk/reward ratio
   - Recent trade outcomes

### Optimization Workflow
1. Run backtests with: `python3 forex_analyzer/mt5_analyzer.py EURUSD H1 --backtest`
2. Train ML model: `python3 forex_analyzer/mt5_analyzer.py EURUSD H1 --train-model`
3. Dashboard automatically applies improvements

---

## 🚨 Important Notes

⚠️ **Demo Mode Limitations:**
- Uses sample data, not real prices
- Signals are for demonstration only
- Not suitable for live trading

✅ **Production Ready:**
- Enable MT5 connection for live data
- Backend is production-grade
- Use reverse proxy (nginx/Apache) for security
- Run behind firewall in production

---

## 📞 Support

### View Detailed Logs
```bash
cat forex_analyzer/logs/dashboard.log
```

### Test Connection
```bash
python3 -c "
import MetaTrader5 as mt5
if mt5.initialize():
    print('✓ MT5 connected')
    mt5.shutdown()
else:
    print('✗ MT5 not connected')
"
```

### Run Analyzer Directly
```bash
# Get a single signal
python3 forex_analyzer/mt5_analyzer.py EURUSD H1

# Run backtest
python3 forex_analyzer/mt5_analyzer.py EURUSD H1 --backtest

# Train ML model
python3 forex_analyzer/mt5_analyzer.py EURUSD H1 --train-model
```

---

## 🎓 Next Steps

1. ✅ Installation complete
2. ✅ Dashboard running
3. ⏭️ Install MT5 for live data
4. ⏭️ Configure trading account
5. ⏭️ Start live analysis

**Your Forex Smart Money Analyzer is ready to use!** 🚀📊