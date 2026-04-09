# 🎯 MT5 Demo Account Setup Guide

## Connect to MT5 Demo Account Instead of Live

If you prefer to use a demo account instead of your live Goat Funded account, here's how to set it up:

---

## 📋 Demo Account Setup Steps

### Step 1: Get a Demo Account
Most brokers offer free demo accounts. Here are some options:

**MetaQuotes Demo Account (Recommended):**
- Visit: https://www.metatrader5.com/en/terminal/start
- Click "Open Demo Account"
- Fill out the registration form
- Download MT5 terminal
- Login with demo credentials
- **Server**: MetaQuotes-Demo

**Other Popular Demo Brokers:**
- **Goat Funded**: https://goatfunded.com/
- **IC Markets**: https://icmarkets.com/au/demo-trading-account
- **Pepperstone**: https://pepperstone.com/en/client-area/demo-account
- **XM**: https://xm.com/forex-demo-account
- **FBS**: https://fbs.com/en/trading-account/demo

### Step 2: Install MetaTrader5 Python Package

**Quick Install (Recommended):**
```bash
./install_mt5.sh
```

**Manual Install:**
```bash
# Download from MetaQuotes (works with all demo accounts)
pip install MetaTrader5
```

Or download the specific version:
```bash
# Visit: https://www.mql5.com/en/docs/integration/python_metatrader5
# Download and install the .whl file
pip install MetaTrader5-5.x.x.whl
```

### Step 3: Login to Demo Account in MT5 Terminal
1. **Launch MT5 terminal**
2. **File → Login to Trade Account**
3. **Enter demo credentials**:
   - Login: Demo account number
   - Password: Demo password
   - Server: Demo server (usually ends with "-Demo")
4. **Click Login**

### Step 4: Enable API Permissions
In MT5 Terminal:
1. **Tools → Options**
2. **Expert Advisors tab**:
   - ✅ "Allow automated trading"
   - ✅ "Allow DLL imports"
   - ✅ "Allow WebRequest for listed URL"

### Step 5: Test Connection
```bash
python3 test_mt5.py
```

You should see:
```
✅ MetaTrader5 Python package is installed
✅ MT5 connection successful!
📊 Account: [demo_account_number] ([demo_server])
💰 Balance: $100000.00 (demo money)
💹 EURUSD Bid: 1.08542, Ask: 1.08544
```

### Step 6: Start Dashboard
```bash
./restart_dashboard.sh
```

The dashboard will now show **real market data** from your demo account instead of synthetic demo data.

---

## 🔄 Switching Between Demo and Live

You can easily switch between demo and live accounts:

1. **Logout** from current account in MT5
2. **Login** to different account (demo/live)
3. **Restart** the dashboard: `./restart_dashboard.sh`

---

## ❓ Demo vs Live Differences

| Feature | Demo Account | Live Account |
|---------|-------------|--------------|
| **Data Quality** | Real market data | Real market data |
| **Money** | Virtual $100k+ | Real money |
| **Risk** | No financial risk | Financial risk |
| **Trading** | Practice only | Real trading |
| **Setup** | Same MT5 package | Same MT5 package |

Both use the same MetaTrader5 Python package and provide identical market data quality.

---

## 🆘 Troubleshooting Demo Connection

**"Demo server not found"**
- Make sure you're using the correct demo server name
- Check broker's website for exact server details

**"Invalid account/password"**
- Double-check demo credentials from broker
- Some brokers require account activation

**Still showing synthetic data**
- Make sure MT5 terminal is logged in
- Restart dashboard after MT5 login
- Check `./status.sh` for connection status

---

## 🚀 Quick Demo Setup Script

Run this to check your demo setup:
```bash
./demo_setup.sh
```

*(Creates a demo-specific setup script)*