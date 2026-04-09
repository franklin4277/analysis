#!/bin/bash
# Forex Analyzer Web Dashboard Deployment Script

echo "🚀 Deploying Forex MT5 Smart Money Analyzer Web Dashboard..."

# Check if we're in the right directory
if [ ! -f "forex_analyzer/web_dashboard.py" ]; then
    echo "❌ Error: Please run this script from the analysis/ directory"
    exit 1
fi

# Install Python dependencies (excluding MT5 which requires manual installation)
echo "📦 Installing Python dependencies..."
pip install flask flask-socketio python-socketio pandas numpy scikit-learn joblib

# Check if MT5 is available
echo "🔍 Checking MT5 availability..."
python3 -c "
try:
    import MetaTrader5 as mt5
    print('✅ MetaTrader5 library found')
    if mt5.initialize():
        print('✅ MT5 connection successful')
        mt5.shutdown()
    else:
        print('⚠️  MT5 initialized but no connection (expected in demo mode)')
except ImportError:
    print('⚠️  MetaTrader5 not available - running in demo mode')
    print('   To enable full functionality:')
    print('   1. Install MetaTrader 5 from your broker')
    print('   2. Install MetaTrader5 Python package from your broker')
    print('   3. Run MT5 and login to an account')
"

# Create systemd service file for production deployment
echo "📝 Creating systemd service file..."
cat > forex_analyzer.service << 'EOF'
[Unit]
Description=Forex MT5 Smart Money Analyzer Web Dashboard
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/analysis
ExecStart=/usr/bin/python3 forex_analyzer/web_dashboard.py EURUSD H1 --host 0.0.0.0 --port 5000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# Create nginx configuration for production
echo "🌐 Creating nginx configuration..."
cat > forex_analyzer.nginx << 'EOF'
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Static files (if needed)
    location /static {
        alias /path/to/analysis/forex_analyzer/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
EOF

# Create Docker deployment option
echo "🐳 Creating Docker configuration..."
cat > Dockerfile << 'EOF'
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY forex_analyzer/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY forex_analyzer/ .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

EXPOSE 5000

CMD ["python", "web_dashboard.py", "EURUSD", "H1", "--host", "0.0.0.0", "--port", "5000"]
EOF

cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  forex-analyzer:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
    restart: unless-stopped
    volumes:
      - ./forex_analyzer:/app
      # Mount MT5 data directory if available
      # - /path/to/mt5/data:/mt5
EOF

# Create environment configuration
echo "⚙️  Creating environment configuration..."
cat > .env.example << 'EOF'
# Forex Analyzer Configuration
SYMBOL=EURUSD
TIMEFRAME=H1
BARS=300
HOST=0.0.0.0
PORT=5000

# MT5 Configuration (if available)
MT5_LOGIN=your_login
MT5_PASSWORD=your_password
MT5_SERVER=your_server

# Flask Configuration
FLASK_ENV=production
SECRET_KEY=your-secret-key-here
EOF

echo "✅ Deployment files created!"
echo ""
echo "🚀 To start the dashboard:"
echo "   python forex_analyzer/web_dashboard.py EURUSD H1 --host 0.0.0.0 --port 5000"
echo ""
echo "🌐 Access at: http://localhost:5000"
echo ""
echo "🐳 For Docker deployment:"
echo "   docker-compose up -d"
echo ""
echo "📋 Production deployment:"
echo "   1. Copy forex_analyzer.service to /etc/systemd/system/"
echo "   2. Copy forex_analyzer.nginx to /etc/nginx/sites-available/"
echo "   3. Enable and start services"
echo ""
echo "⚠️  Note: Full MT5 functionality requires MT5 installation and login"