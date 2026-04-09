# 🚀 MetaQuotes Demo Account Setup

## Official MetaTrader 5 Demo Account

MetaQuotes provides official demo accounts that work perfectly with the standard MetaTrader5 Python package. This is the **easiest option** for getting real market data.

---

## 📋 MetaQuotes Demo Setup Steps

### Step 1: Register for MetaQuotes Demo Account
1. **Visit the official website**: https://www.metatrader5.com/en/terminal/start
2. **Click "Open Demo Account"**
3. **Fill out the registration form**:
   - Name
   - Email
   - Phone (optional)
   - Country
4. **Check your email** for account credentials
5. **Note down your details**:
   - **Login/Account Number**: (usually 8-9 digits)
   - **Password**: (usually sent via email)
   - **Server**: MetaQuotes-Demo

### Step 2: Download MT5 Terminal
1. **From the same page**, click "Download MetaTrader 5"
2. **Choose your platform** (Windows/Mac/Linux)
3. **Install the MT5 terminal**

### Step 3: Login to Demo Account
1. **Launch MT5 terminal**
2. **Click "File" → "Login to Trade Account"**
3. **Enter your demo credentials**:
   - **Login**: Your demo account number
   - **Password**: Your demo password
   - **Server**: MetaQuotes-Demo
4. **Click "Login"**

### Step 4: Enable API Access
In MT5 Terminal:
1. **Tools → Options**
2. **Expert Advisors tab**:
   - ✅ Check "Allow automated trading"
   - ✅ Check "Allow DLL imports"
   - ✅ Check "Allow WebRequest for listed URL"

### Step 5: Install MetaTrader5 Python Package
```bash
./install_mt5.sh
```
This will guide you to download the official MetaTrader5 package.

### Step 6: Test Connection
```bash
python3 test_mt5.py
```

You should see:
```
✅ MetaTrader5 Python package is installed
✅ MT5 connection successful!
📊 Account: [your_demo_number] (MetaQuotes-Demo)
💰 Balance: $10000.00
💹 EURUSD Bid: 1.08542, Ask: 1.08544
```

### Step 7: Start Dashboard
```bash
./restart_dashboard.sh
```

---

## 🎯 Why MetaQuotes Demo is Perfect

| Feature | MetaQuotes Demo |
|---------|-----------------|
| **Setup Time** | 5-10 minutes |
| **MT5 Package** | Official package works |
| **Market Data** | Real-time EURUSD |
| **Server** | MetaQuotes-Demo |
| **Cost** | Free |
| **Trading** | Practice only |

---

## 🔧 Troubleshooting

**"Server not found"**
- Make sure server is exactly: `MetaQuotes-Demo`
- Check if MT5 terminal is updated

**"Invalid account/password"**
- Double-check credentials from email
- Try resetting password on the website

**"No connection"**
- Make sure MT5 terminal is running and logged in
- Check internet connection
- Try restarting MT5 terminal

---

## 🚀 Quick Start Commands

```bash
# 1. Install MT5 package
./install_mt5.sh

# 2. Get demo account at: https://www.metatrader5.com/en/terminal/start

# 3. Test connection
python3 test_mt5.py

# 4. Start dashboard
./restart_dashboard.sh
```

---

## 📞 Support

- **MetaQuotes Support**: https://www.mql5.com/en/contact
- **MT5 Documentation**: https://www.metatrader5.com/en/terminal/help/start
- **Python Integration**: https://www.mql5.com/en/docs/integration/python_metatrader5

The MetaQuotes demo account gives you **real market data** with the **easiest setup** possible!