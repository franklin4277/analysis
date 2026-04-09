# 🚀 Goat Funded MT5 Setup Guide

## Specific Instructions for Goat Funded MT5

Goat Funded is a proprietary trading firm that provides funded accounts. Here's how to connect their MT5 to your Forex Smart Money Analyzer:

---

## 📋 Goat Funded MT5 Setup Steps

### Step 1: Download Goat Funded MT5
1. **Visit Goat Funded Website**: https://goatfunded.com/
2. **Login to your account**
3. **Go to "Downloads" or "Platform" section**
4. **Download the MT5 terminal** for your operating system
5. **Install the MT5 terminal**

### Step 2: Login to Your Goat Funded Account
1. **Launch MT5 terminal**
2. **Click "File" → "Login to Trade Account"**
3. **Enter your credentials**:
   - **Login**: Your Goat Funded account number
   - **Password**: Your trading password
   - **Server**: Usually something like `GoatFunded-Demo` or `GoatFunded-Live`
4. **Click "Login"**

### Step 3: Download MetaTrader5 Python Package
Goat Funded uses standard MetaTrader 5, so you need the official MT5 Python package:

**Option 1: From MetaQuotes (Recommended)**
```bash
# Visit: https://www.mql5.com/en/docs/integration/python_metatrader5
# Download the MetaTrader5 package
# Then install:
pip install /path/to/MetaTrader5-5.x.x.whl
```

**Option 2: Direct Download**
```bash
# Download from official source
wget https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/MetaTrader5-5.0.45-cp312-cp312-win_amd64.whl
pip install MetaTrader5-5.0.45-cp312-cp312-win_amd64.whl
```

### Step 4: Enable API Access in MT5
1. **In MT5 terminal**: Tools → Options
2. **Expert Advisors tab**:
   - ✅ Check "Allow automated trading"
   - ✅ Check "Allow DLL imports"
   - ✅ Check "Allow WebRequest for listed URL"
3. **Email tab** (for email alerts):
   - Configure SMTP settings if you want email notifications

### Step 5: Test Connection
Run our test script:
```bash
python3 test_mt5.py
```

You should see output like:
```
✅ MetaTrader5 Python package is installed
✅ MT5 connection successful!
📊 Account: [your_goat_funded_account] (GoatFunded-Demo)
💰 Balance: $[your_balance]
💹 EURUSD Bid: [current_price], Ask: [current_price]
```

### Step 6: Start the Dashboard
```bash
./restart_dashboard.sh
```

---

## 🔧 Goat Funded Specific Configuration

### Server Names
Common Goat Funded MT5 servers:
- `GoatFunded-Demo` (for demo accounts)
- `GoatFunded-Live` (for live funded accounts)
- `GoatFunded-Demo2` (additional demo servers)

### Account Types
- **Demo Accounts**: For testing strategies
- **Evaluation Accounts**: For passing challenges
- **Funded Accounts**: Live trading with firm capital

### Symbol Availability
Goat Funded typically provides:
- Major forex pairs (EURUSD, GBPUSD, USDJPY, etc.)
- Indices (US30, GER30, etc.)
- Commodities (XAUUSD, XAGUSD, etc.)
- Crypto pairs

---

## ⚙️ Custom Configuration for Goat Funded

Create a `.env` file for Goat Funded specific settings:
```bash
cat > .env << 'EOF'
# Goat Funded MT5 Configuration
SYMBOL=EURUSD
TIMEFRAME=H1
BARS=500
PORT=5001

# Optional: Account credentials (if needed)
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=GoatFunded-Demo
EOF
```

---

## 🧪 Testing with Goat Funded

### Verify EURUSD Data
```bash
python3 -c "
import MetaTrader5 as mt5
mt5.initialize()
symbol = 'EURUSD'
tick = mt5.symbol_info_tick(symbol)
if tick:
    print(f'EURUSD: Bid={tick.bid:.5f}, Ask={tick.ask:.5f}')
    print(f'Spread: {(tick.ask - tick.bid) * 10000:.1f} pips')
else:
    print('EURUSD not available - add to Market Watch')
mt5.shutdown()
"
```

### Check Account Info
```bash
python3 -c "
import MetaTrader5 as mt5
mt5.initialize()
account = mt5.account_info()
if account:
    print(f'Account: {account.login}')
    print(f'Server: {account.server}')
    print(f'Balance: ${account.balance:.2f}')
    print(f'Equity: ${account.equity:.2f}')
mt5.shutdown()
"
```

---

## 🚨 Goat Funded Specific Notes

### Account Restrictions
- **Demo accounts**: May have limitations on lot sizes or symbols
- **Evaluation accounts**: Strict rules for passing challenges
- **Funded accounts**: Full access but must follow risk rules

### Trading Hours
- **Forex**: 24/5 (Sunday 5pm EST to Friday 5pm EST)
- **Indices**: Usually 24/5 with some exceptions
- **Crypto**: 24/7 availability

### Risk Management
Goat Funded has specific rules:
- Maximum drawdown limits
- Daily loss limits
- Minimum trading days requirements
- Profit targets for evaluation phases

### Support
- **Goat Funded Support**: Use their client portal or live chat
- **MT5 Issues**: Contact Goat Funded support for MT5-specific problems
- **API Issues**: Check MetaTrader documentation

---

## 🎯 Expected Results

After successful setup:

1. **Dashboard shows "Live MT5 Mode"**
2. **Prices match your Goat Funded MT5 terminal exactly**
3. **Real-time updates** as market moves
4. **Live signal generation** based on actual market data
5. **Backtesting** works with historical Goat Funded data

---

## 🔍 Troubleshooting Goat Funded Issues

### "Server not found"
- Double-check server name in MT5 login
- Try different server variations
- Contact Goat Funded support

### "Invalid account"
- Verify account number and password
- Check if account is active
- Demo accounts may expire

### "Symbol not available"
- Add EURUSD to Market Watch in MT5
- Check symbol spelling
- Some symbols may be restricted

### "Connection timeout"
- Check internet connection
- Restart MT5 terminal
- Try different server

---

## 📞 Goat Funded Support

- **Website**: https://goatfunded.com/
- **Client Portal**: Login to view account details
- **Live Chat**: Available on their website
- **Email**: support@goatfunded.com

---

## ✅ Quick Verification

Run this after setup:
```bash
./status.sh
```

Should show:
```
✅ Dashboard is RUNNING
✅ MT5 CONNECTED - Live Mode Available
   Account: [your_account] (GoatFunded-Demo)
```

Then visit `http://localhost:5001` - prices should match your MT5 terminal!

---

**Need help with any step?** Let me know what specific issue you're encountering with Goat Funded MT5 setup! 🎯