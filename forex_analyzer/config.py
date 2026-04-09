"""Configuration for Forex Analyzer Web Dashboard."""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent.parent

# Application settings
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
SECRET_KEY = os.getenv('SECRET_KEY', 'forex-analyzer-dev-key')

# Flask settings
FLASK_ENV = os.getenv('FLASK_ENV', 'production')
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', 5001))

# Analyzer settings
SYMBOL = os.getenv('SYMBOL', 'EURUSD')
TIMEFRAME = os.getenv('TIMEFRAME', 'H1')
BARS = int(os.getenv('BARS', 300))

# Data paths
LOG_DIR = BASE_DIR / 'forex_analyzer' / 'logs'
MODEL_DIR = BASE_DIR / 'forex_analyzer' / 'models'
DATA_DIR = BASE_DIR / 'forex_analyzer' / 'data'

# Ensure directories exist
LOG_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# MT5 settings
MT5_LOGIN = os.getenv('MT5_LOGIN', '')
MT5_PASSWORD = os.getenv('MT5_PASSWORD', '')
MT5_SERVER = os.getenv('MT5_SERVER', '')
