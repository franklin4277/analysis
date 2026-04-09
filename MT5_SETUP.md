# 🔗 Connecting to Real MT5 Data

## Current Status: Demo Mode Active
Your dashboard is currently showing **sample data** because the MetaTrader5 Python package is not installed. Here's how to connect to real MT5 data:

---

## 📋 Step-by-Step Setup

### Step 1: Install MetaTrader5 Python Package

**Option A: From Your Broker (Recommended)**
1. Visit your broker's website
2. Look for "API", "Python", or "Integration" section
3. Download the MetaTrader5 wheel file (`.whl`)
4. Install: `pip install /path/to/MetaTrader5-5.x.x.whl`

**Option B: From MetaQuotes**
1. Visit: https://www.mql5.com/en/docs/integration/python_metatrader5
2. Download the official package
3. Install: `pip install /path/to/metatrader5-5.x.x.whl`

**Common Brokers:**
- IC Markets: https://icmarkets.com/au/platform/api
- Pepperstone: https://pepperstone.com/en/client-resources/api
- Admiral Markets: https://admiralmarkets.com/education/articles/forex-trading/python-trading
- XM: https://xm.com/forex-trading/python-trading
- FBS: https://fbs.com/en/trading-platforms/metatrader-5/api

### Step 2: Install & Setup MetaTrader 5 Terminal

1. **Download MT5**: Get from your broker or https://www.metatrader5.com/
2. **Install MT5** on your system
3. **Launch MT5 Terminal**
4. **Login to Account**:
   - Enter your account number
   - Enter password
   - Select server
   - Click "Login"

### Step 3: Enable API Access

In MT5 Terminal:
1. Go to **Tools → Options**
2. Click **Expert Advisors** tab
3. Check:
   - ✅ "Allow automated trading"
   - ✅ "Allow DLL imports"
   - ✅ "Allow WebRequest for listed URL"
4. For email alerts: Configure **Tools → Options → Email**

### Step 4: Test Connection

Run the test script:
```bash
python3 test_mt5.py
```

You should see:
```
✅ MetaTrader5 Python package is installed
✅ MT5 connection successful!
📊 Account: [your_account] ([server])
💰 Balance: $[balance]
💹 EURUSD Bid: [current_price], Ask: [current_price]
```

### Step 5: Restart Dashboard

```bash
./restart_dashboard.sh
```

The dashboard will automatically detect MT5 and switch to **Live Mode**.

---

## 🔍 Troubleshooting

### "MetaTrader5 package not found"
- Download from your broker's website
- Make sure it's the correct version for your MT5 terminal
- Install with: `pip install MetaTrader5-5.x.x.whl`

### "MT5 connection failed"
- Ensure MT5 terminal is running
- Verify you're logged into an account
- Check if account is active (not demo expired)
- Try restarting MT5 terminal

### "No account info"
- You might be logged in but account data not accessible
- Try logging out and back in to MT5
- Check account status with your broker

### "Could not get EURUSD price data"
- EURUSD might not be in your Market Watch
- In MT5: Right-click Market Watch → Show All
- Find EURUSD and double-click to add it

### Dashboard Still Shows Demo Data
- Restart the dashboard after MT5 connection works
- Check dashboard logs: `tail -f forex_analyzer/logs/dashboard.log`
- Verify MT5 is still running and connected

---

## ⚙️ Advanced Configuration

### Custom Symbol/Timeframe
Create `.env` file:
```bash
cat > .env << 'EOF'
SYMBOL=EURUSD
TIMEFRAME=H1
BARS=500
PORT=5001
EOF
```

### Account Credentials (Optional)
```bash
cat >> .env << 'EOF'
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=your_server
EOF
```

### Multiple Accounts
You can create different config files and run multiple dashboards:
```bash
python3 forex_analyzer/web_dashboard.py GBPUSD H4 --port 5002
```

---

## 📊 Verification Steps

1. **MT5 Terminal**: Should show green connection status
2. **Test Script**: `python3 test_mt5.py` should show account info
3. **Dashboard**: Should show "Live MT5 Mode" indicator
4. **Prices**: Should match your MT5 terminal exactly
5. **Real-time**: Prices should update as market moves

---

## 🚨 Important Notes

- **Keep MT5 Running**: The dashboard connects to your running MT5 instance
- **Account Permissions**: Ensure your account allows API access
- **Firewall**: May need to allow MT5 through firewall
- **Version Match**: MT5 Python package must match your MT5 terminal version
- **Demo vs Live**: Demo accounts work the same as live accounts

---

## 🎯 Expected Result

After setup, your dashboard will show:
- ✅ **Live MT5 Mode** indicator
- ✅ **Real EURUSD prices** matching your MT5 terminal
- ✅ **Real-time price updates**
- ✅ **Actual market data** for analysis
- ✅ **Live signal generation** based on real data

The price on your web dashboard will now perfectly match your MT5 window! 🎉📈