#!/usr/bin/env python3
"""Web Dashboard for Forex MT5 Analyzer with real-time visualization."""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit

# Try to import MT5 analyzer, fallback to demo mode
try:
    from mt5_analyzer import ForexMT5Analyzer, SetupSignal, BacktestResult
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    # Define demo dataclasses
    from dataclasses import dataclass, field
    from typing import Dict, List, Any, Optional
    from datetime import datetime

    @dataclass
    class SetupSignal:
        bias: str
        setup_type: str
        grade: str
        recommended: bool
        notes: str
        entry_zone: tuple
        stop_loss: float
        targets: Dict[str, float]
        active_levels: Dict[str, float]
        session_info: Dict[str, Any]
        price_position: str
        liquidity_zones: List[Dict[str, Any]]
        ml_score: Optional[float] = None

    @dataclass
    class BacktestResult:
        time: datetime
        signal: SetupSignal
        win: Optional[bool]
        rr: Optional[float]
        hit_level: Optional[str] = None
    print("⚠️  MT5 not available - running in demo mode")


class DemoAnalyzer:
    """Demo analyzer that provides sample data when MT5 is not available."""

    def __init__(self, symbol: str = "EURUSD", timeframe: str = "H1", bars: int = 300):
        self.symbol = symbol
        self.timeframe = timeframe
        self.bars = bars
        self.df = self._generate_sample_data()

    def _generate_sample_data(self) -> pd.DataFrame:
        """Generate sample price data for demo purposes."""
        import numpy as np

        # Generate timestamps
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=self.bars)
        times = pd.date_range(start=start_time, end=end_time, freq='1h')[:self.bars]

        # Generate realistic price data
        np.random.seed(42)  # For reproducible demo data
        base_price = 1.0850
        prices = []
        current_price = base_price

        for _ in range(len(times)):
            # Random walk with some trend
            change = np.random.normal(0, 0.001)  # Small random changes
            current_price += change
            prices.append(current_price)

        # Create OHLC data
        data = []
        for i, price in enumerate(prices):
            high = price + abs(np.random.normal(0, 0.0005))
            low = price - abs(np.random.normal(0, 0.0005))
            open_price = prices[i-1] if i > 0 else price
            close = price

            data.append({
                'time': times[i],
                'open': open_price,
                'high': high,
                'low': low,
                'close': close,
                'tick_volume': np.random.randint(1000, 10000),
                'spread': 2,
                'real_volume': 0
            })

        df = pd.DataFrame(data)
        df['typical'] = (df['open'] + df['high'] + df['low'] + df['close']) / 4.0
        df['body'] = abs(df['close'] - df['open'])
        df['range'] = df['high'] - df['low']

        # Add session and other required columns
        df['session'] = df['time'].apply(lambda x: self._get_session(x))
        df['session_date'] = df['time'].apply(lambda x: x.date())

        return df

    def _get_session(self, dt: datetime) -> str:
        """Determine trading session based on time."""
        hour = dt.hour
        if 8 <= hour < 17:  # 8:00-16:59 UTC (London session)
            return "London"
        elif 0 <= hour < 8:  # 00:00-07:59 UTC (Asian session)
            return "Asian"
        else:  # 17:00-23:59 UTC (New York session)
            return "New York"

    def run(self):
        """Generate a sample signal."""
        # Ensure data is initialized
        if self.df is None:
            self.df = self._generate_sample_data()
            self.detect_sessions()
            self.calculate_volume_profile()
            self.determine_price_position()
            self.calculate_vwap()
            self.detect_structure()
            self.analyze_momentum()

        # Get current market data
        current = self.df.iloc[-1]
        close = float(current['close'])

        # Generate sample levels
        levels = {
            "Asian High": close + 0.0020,
            "Asian Low": close - 0.0020,
            "VAH": close + 0.0015,
            "VAL": close - 0.0015,
            "POC": close + 0.0005,
        }

        zone_delta = 0.0006  # 6 pips
        entry_low = close - zone_delta
        entry_high = close + zone_delta

        # Sample signal
        return SetupSignal(
            bias="bullish",
            setup_type="POC Pullback Continuation",
            grade="A",
            recommended=True,
            notes="Demo mode: Sample signal showing POC pullback setup with strong bullish bias.",
            entry_zone=(entry_low, entry_high),
            stop_loss=close - zone_delta * 2,
            targets={"POC": levels["POC"], "VAH": levels["VAH"], "Asian High": levels["Asian High"]},
            active_levels=levels,
            session_info={"current_session": "London", "in_trading_window": True, "price_position": "Below VAH"},
            price_position="Below VAH",
            liquidity_zones=[
                {"name": "Asian High", "type": "resistance", "price": levels["Asian High"]},
                {"name": "VAH", "type": "resistance", "price": levels["VAH"]},
                {"name": "POC", "type": "support", "price": levels["POC"]},
            ],
            ml_score=0.85
        )

    def backtest(self):
        """Generate sample backtest results."""
        from mt5_analyzer import BacktestResult

        results = []
        for i in range(min(50, len(self.df) - 10)):  # Sample 50 results
            idx = len(self.df) - 50 + i
            row = self.df.iloc[idx]

            # Generate sample signal
            signal = self.run()

            # Simulate outcome
            win = i % 3 != 0  # ~67% win rate
            rr = 2.5 if win else -1.0

            results.append(BacktestResult(
                time=row['time'],
                signal=signal,
                win=win,
                rr=rr,
                hit_level="POC" if win else None
            ))

        return results

    def detect_sessions(self):
        """Mock session detection."""
        pass

    def calculate_volume_profile(self):
        """Mock volume profile calculation."""
        # Add mock profile data
        self.profile = type('MockProfile', (), {
            'vah': self.df['close'].iloc[-1] + 0.0015,
            'val': self.df['close'].iloc[-1] - 0.0015,
            'poc': self.df['close'].iloc[-1] + 0.0005,
            'price_bins': pd.DataFrame()
        })()

        self.session_markers = {
            'Asian High': self.df['close'].iloc[-1] + 0.0020,
            'Asian Low': self.df['close'].iloc[-1] - 0.0020,
        }

    def determine_price_position(self):
        """Mock price position."""
        self.price_position = "Below VAH"

    def calculate_vwap(self):
        """Mock VWAP calculation."""
        self.bias = "bullish"

    def detect_structure(self):
        """Mock structure detection."""
        self.structure = "bullish"

    def analyze_momentum(self):
        """Mock momentum analysis."""
        self.momentum = "strong"

    def scan_setups(self):
        """Mock setup scanning."""
        return self.run()

    def apply_model(self, signal):
        """Mock ML application."""
        return signal

    def train_model(self, results, model_path):
        """Mock model training."""
        return 0.85  # Mock accuracy

    def load_ml_model(self, model_path):
        """Mock model loading."""
        pass


class WebDashboard:
    """Web dashboard for real-time forex analysis visualization."""

    def __init__(self, symbol: str = "EURUSD", timeframe: str = "H1", bars: int = 300):
        self.symbol = symbol
        self.timeframe = timeframe
        self.bars = bars

        # Use real analyzer if MT5 available, otherwise demo
        if MT5_AVAILABLE:
            self.analyzer = ForexMT5Analyzer(symbol, timeframe, bars)
            self.demo_mode = False
        else:
            self.analyzer = DemoAnalyzer(symbol, timeframe, bars)
            self.demo_mode = True

        self.app = Flask(__name__)
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.current_signal: Optional[Dict[str, Any]] = None
        self.backtest_results: List[Dict[str, Any]] = []
        self.is_monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None

        self._setup_routes()
        self._setup_socket_events()

    def _setup_routes(self) -> None:
        """Setup Flask routes."""

        @self.app.route('/')
        def index():
            mode = "Demo Mode" if self.demo_mode else "Live MT5"
            return render_template('dashboard.html',
                                 symbol=self.symbol,
                                 timeframe=self.timeframe,
                                 mode=mode)

        @self.app.route('/api/signal')
        def get_signal():
            """Get current signal data."""
            try:
                if not self.current_signal:
                    signal = self.analyzer.run()
                    self.current_signal = self._signal_to_dict(signal)
                return jsonify(self.current_signal)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/backtest')
        def get_backtest():
            """Get backtest results."""
            try:
                if not self.backtest_results:
                    results = self.analyzer.backtest()
                    self.backtest_results = [self._backtest_result_to_dict(r) for r in results]
                return jsonify(self.backtest_results)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/chart-data')
        def get_chart_data():
            """Get chart data for visualization."""
            try:
                if self.analyzer.df is None:
                    # Initialize analyzer data
                    self.analyzer.detect_sessions()
                    self.analyzer.calculate_volume_profile()
                    self.analyzer.determine_price_position()
                    self.analyzer.calculate_vwap()
                    self.analyzer.detect_structure()
                    self.analyzer.analyze_momentum()

                df = self.analyzer.df.tail(100)  # Last 100 bars for chart
                chart_data = {
                    'times': [t.isoformat() for t in df['time']],
                    'opens': df['open'].tolist(),
                    'highs': df['high'].tolist(),
                    'lows': df['low'].tolist(),
                    'closes': df['close'].tolist(),
                    'volumes': df['tick_volume'].tolist(),
                    'sessions': df['session'].tolist(),
                    'levels': {
                        'vah': getattr(self.analyzer.profile, 'vah', None) if hasattr(self.analyzer, 'profile') else None,
                        'val': getattr(self.analyzer.profile, 'val', None) if hasattr(self.analyzer, 'profile') else None,
                        'poc': getattr(self.analyzer.profile, 'poc', None) if hasattr(self.analyzer, 'profile') else None,
                        'asian_high': self.analyzer.session_markers.get('Asian High') if hasattr(self.analyzer, 'session_markers') else None,
                        'asian_low': self.analyzer.session_markers.get('Asian Low') if hasattr(self.analyzer, 'session_markers') else None,
                    }
                }
                return jsonify(chart_data)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

    def _setup_socket_events(self) -> None:
        """Setup SocketIO events for real-time updates."""

        @self.socketio.on('connect')
        def handle_connect():
            mode_msg = "Demo Mode" if self.demo_mode else "Live MT5 Mode"
            emit('status', {'message': f'Connected to Forex Analyzer ({mode_msg})'})

        @self.socketio.on('disconnect')
        def handle_disconnect():
            print('Client disconnected')

        @self.socketio.on('start_monitoring')
        def handle_start_monitoring(data):
            """Start real-time monitoring."""
            interval = data.get('interval', 30)  # seconds
            if not self.is_monitoring:
                self.is_monitoring = True
                self.monitor_thread = threading.Thread(target=self._monitor_loop, args=(interval,))
                self.monitor_thread.daemon = True
                self.monitor_thread.start()
                emit('status', {'message': f'Started monitoring every {interval}s'})

        @self.socketio.on('stop_monitoring')
        def handle_stop_monitoring():
            """Stop real-time monitoring."""
            self.is_monitoring = False
            if self.monitor_thread:
                self.monitor_thread.join(timeout=1)
            emit('status', {'message': 'Stopped monitoring'})

        @self.socketio.on('refresh_signal')
        def handle_refresh_signal():
            """Manually refresh signal."""
            try:
                signal = self.analyzer.run()
                signal_dict = self._signal_to_dict(signal)
                self.current_signal = signal_dict
                emit('signal_update', signal_dict)
            except Exception as e:
                emit('error', {'message': str(e)})

    def _monitor_loop(self, interval: int) -> None:
        """Background monitoring loop."""
        while self.is_monitoring:
            try:
                signal = self.analyzer.run()
                signal_dict = self._signal_to_dict(signal)

                # Check if signal changed
                if self._signal_changed(signal_dict):
                    self.current_signal = signal_dict
                    self.socketio.emit('signal_update', signal_dict)

                time.sleep(interval)
            except Exception as e:
                self.socketio.emit('error', {'message': f'Monitoring error: {str(e)}'})
                time.sleep(5)  # Wait before retrying

    def _signal_changed(self, new_signal: Dict[str, Any]) -> bool:
        """Check if signal has changed significantly."""
        if not self.current_signal:
            return True

        old = self.current_signal
        new = new_signal

        # Check key changes
        key_fields = ['setup_type', 'grade', 'bias', 'recommended']
        return any(old.get(field) != new.get(field) for field in key_fields)

    def _signal_to_dict(self, signal) -> Dict[str, Any]:
        """Convert SetupSignal to dictionary."""
        return {
            'bias': signal.bias,
            'setup_type': signal.setup_type,
            'grade': signal.grade,
            'recommended': signal.recommended,
            'entry_zone': signal.entry_zone,
            'stop_loss': signal.stop_loss,
            'targets': signal.targets,
            'active_levels': signal.active_levels,
            'session_info': signal.session_info,
            'price_position': signal.price_position,
            'liquidity_zones': signal.liquidity_zones,
            'ml_score': signal.ml_score,
            'notes': signal.notes,
            'timestamp': datetime.now().isoformat()
        }

    def _backtest_result_to_dict(self, result) -> Dict[str, Any]:
        """Convert BacktestResult to dictionary."""
        return {
            'time': result.time.isoformat(),
            'setup_type': result.signal.setup_type,
            'grade': result.signal.grade,
            'win': result.win,
            'rr': result.rr,
            'hit_level': result.hit_level,
            'entry_zone': result.signal.entry_zone,
            'targets': result.signal.targets,
            'notes': result.signal.notes
        }

    def run(self, host: str = '0.0.0.0', port: int = 5000, debug: bool = False) -> None:
        """Run the web dashboard."""
        mode = "Demo Mode" if self.demo_mode else "Live MT5 Mode"
        print(f"🚀 Starting Forex Analyzer Web Dashboard ({mode}) on http://{host}:{port}")
        print(f"📊 Monitoring {self.symbol} {self.timeframe}")
        if self.demo_mode:
            print("⚠️  Running in demo mode - install MT5 for live data")
        self.socketio.run(self.app, host=host, port=port, debug=debug)


class WebDashboard:
    """Web dashboard for real-time forex analysis visualization."""

    def __init__(self, symbol: str = "EURUSD", timeframe: str = "H1", bars: int = 300):
        self.symbol = symbol
        self.timeframe = timeframe
        self.bars = bars

        # Use real analyzer if MT5 available, otherwise demo
        if MT5_AVAILABLE:
            self.analyzer = ForexMT5Analyzer(symbol, timeframe, bars)
            self.demo_mode = False
        else:
            self.analyzer = DemoAnalyzer(symbol, timeframe, bars)
            self.demo_mode = True

        self.app = Flask(__name__)
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.current_signal: Optional[Dict[str, Any]] = None
        self.backtest_results: List[Dict[str, Any]] = []
        self.is_monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None

        self._setup_routes()
        self._setup_socket_events()

    def _setup_routes(self) -> None:
        """Setup Flask routes."""

        @self.app.route('/')
        def index():
            return render_template('dashboard.html',
                                 symbol=self.symbol,
                                 timeframe=self.timeframe)

        @self.app.route('/api/signal')
        def get_signal():
            """Get current signal data."""
            try:
                if not self.current_signal:
                    signal = self.analyzer.run()
                    self.current_signal = self._signal_to_dict(signal)
                return jsonify(self.current_signal)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/backtest')
        def get_backtest():
            """Get backtest results."""
            try:
                if not self.backtest_results:
                    results = self.analyzer.backtest()
                    self.backtest_results = [self._backtest_result_to_dict(r) for r in results]
                return jsonify(self.backtest_results)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/chart-data')
        def get_chart_data():
            """Get chart data for visualization."""
            try:
                if self.analyzer.df is None:
                    # Initialize analyzer data
                    if hasattr(self.analyzer, 'load_data'):
                        self.analyzer.load_data()
                        self.analyzer.detect_sessions()
                        self.analyzer.calculate_volume_profile()
                    else:
                        # Demo analyzer - data is initialized in run()
                        self.analyzer.run()

                df = self.analyzer.df.tail(100)  # Last 100 bars for chart
                chart_data = {
                    'times': [t.isoformat() for t in df['time']],
                    'opens': df['open'].tolist(),
                    'highs': df['high'].tolist(),
                    'lows': df['low'].tolist(),
                    'closes': df['close'].tolist(),
                    'volumes': df['tick_volume'].tolist(),
                    'sessions': df['session'].tolist(),
                    'levels': {
                        'vah': getattr(self.analyzer, 'profile', None) and getattr(self.analyzer.profile, 'vah', None),
                        'val': getattr(self.analyzer, 'profile', None) and getattr(self.analyzer.profile, 'val', None),
                        'poc': getattr(self.analyzer, 'profile', None) and getattr(self.analyzer.profile, 'poc', None),
                        'asian_high': getattr(self.analyzer, 'session_markers', {}).get('Asian High'),
                        'asian_low': getattr(self.analyzer, 'session_markers', {}).get('Asian Low'),
                    }
                }
                return jsonify(chart_data)
            except Exception as e:
                return jsonify({'error': str(e)}), 500

    def _setup_socket_events(self) -> None:
        """Setup SocketIO events for real-time updates."""

        @self.socketio.on('connect')
        def handle_connect():
            print('Client connected')
            emit('status', {'message': 'Connected to Forex Analyzer'})

        @self.socketio.on('disconnect')
        def handle_disconnect():
            print('Client disconnected')

        @self.socketio.on('start_monitoring')
        def handle_start_monitoring(data):
            """Start real-time monitoring."""
            interval = data.get('interval', 30)  # seconds
            if not self.is_monitoring:
                self.is_monitoring = True
                self.monitor_thread = threading.Thread(target=self._monitor_loop, args=(interval,))
                self.monitor_thread.daemon = True
                self.monitor_thread.start()
                emit('status', {'message': f'Started monitoring every {interval}s'})

        @self.socketio.on('stop_monitoring')
        def handle_stop_monitoring():
            """Stop real-time monitoring."""
            self.is_monitoring = False
            if self.monitor_thread:
                self.monitor_thread.join(timeout=1)
            emit('status', {'message': 'Stopped monitoring'})

        @self.socketio.on('refresh_signal')
        def handle_refresh_signal():
            """Manually refresh signal."""
            try:
                signal = self.analyzer.run()
                signal_dict = self._signal_to_dict(signal)
                self.current_signal = signal_dict
                emit('signal_update', signal_dict)
            except Exception as e:
                emit('error', {'message': str(e)})

    def _monitor_loop(self, interval: int) -> None:
        """Background monitoring loop."""
        while self.is_monitoring:
            try:
                signal = self.analyzer.run()
                signal_dict = self._signal_to_dict(signal)

                # Check if signal changed
                if self._signal_changed(signal_dict):
                    self.current_signal = signal_dict
                    self.socketio.emit('signal_update', signal_dict)

                time.sleep(interval)
            except Exception as e:
                self.socketio.emit('error', {'message': f'Monitoring error: {str(e)}'})
                time.sleep(5)  # Wait before retrying

    def _signal_changed(self, new_signal: Dict[str, Any]) -> bool:
        """Check if signal has changed significantly."""
        if not self.current_signal:
            return True

        old = self.current_signal
        new = new_signal

        # Check key changes
        key_fields = ['setup_type', 'grade', 'bias', 'recommended']
        return any(old.get(field) != new.get(field) for field in key_fields)

    def _signal_to_dict(self, signal) -> Dict[str, Any]:
        """Convert SetupSignal to dictionary."""
        return {
            'bias': signal.bias,
            'setup_type': signal.setup_type,
            'grade': signal.grade,
            'recommended': signal.recommended,
            'entry_zone': signal.entry_zone,
            'stop_loss': signal.stop_loss,
            'targets': signal.targets,
            'active_levels': signal.active_levels,
            'session_info': signal.session_info,
            'price_position': signal.price_position,
            'liquidity_zones': signal.liquidity_zones,
            'ml_score': signal.ml_score,
            'notes': signal.notes,
            'timestamp': datetime.now().isoformat()
        }

    def _backtest_result_to_dict(self, result) -> Dict[str, Any]:
        """Convert BacktestResult to dictionary."""
        return {
            'time': result.time.isoformat(),
            'setup_type': result.signal.setup_type,
            'grade': result.signal.grade,
            'win': result.win,
            'rr': result.rr,
            'hit_level': result.hit_level,
            'entry_zone': result.signal.entry_zone,
            'targets': result.signal.targets,
            'notes': result.signal.notes
        }

    def run(self, host: str = '0.0.0.0', port: int = 5000, debug: bool = False) -> None:
        """Run the web dashboard."""
        print(f"Starting Forex Analyzer Web Dashboard on http://{host}:{port}")
        print(f"Monitoring {self.symbol} {self.timeframe}")
        self.socketio.run(self.app, host=host, port=port, debug=debug)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Forex MT5 Web Dashboard")
    parser.add_argument("symbol", type=str, help="Symbol to analyze")
    parser.add_argument("timeframe", type=str, nargs="?", default="H1", help="Timeframe")
    parser.add_argument("--bars", type=int, default=300, help="Number of bars to load")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind to")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")

    args = parser.parse_args()

    dashboard = WebDashboard(args.symbol, args.timeframe, args.bars)
    dashboard.run(args.host, args.port, args.debug)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())