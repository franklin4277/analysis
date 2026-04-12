#!/usr/bin/env python3
"""Web dashboard for Forex MT5 live analysis."""
from __future__ import annotations

import argparse
import threading
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import MetaTrader5 as mt5
from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO, emit

from forex_analyzer.config import DATA_DIR, MODEL_DIR
from forex_analyzer.mt5_analyzer import ForexMT5Analyzer, SetupSignal, StrategyProfile


class WebDashboard:
    def __init__(
        self,
        symbol: str = "EURUSD",
        timeframe: str = "H1",
        bars: int = 300,
        backtest_days: int = 30,
        backtest_session_only: bool = False,
        backtest_session_filter: str = "all",
        min_rr: float = 1.2,
        setup_focus: str = "",
        news_json: str = "",
    ):
        self.symbol = symbol.upper()
        self.timeframe = timeframe.upper()
        self.bars = bars
        self.backtest_days = int(backtest_days)
        self.backtest_bars = int(bars)
        self.backtest_session_only = bool(backtest_session_only)
        self.backtest_session_filter = str(backtest_session_filter or "all").strip() or "all"
        self.min_rr = min_rr
        self.setup_focus = setup_focus
        self.news_json = news_json
        self.signal_log = str(DATA_DIR / "live_signals.jsonl")
        self.outcome_journal = str(DATA_DIR / "outcome_journal.jsonl")
        self.model_path = ""
        self.analyzer = None  # type: ignore[assignment]
        self._create_analyzer(self.symbol, self.timeframe, bars, min_rr=min_rr, setup_focus=setup_focus)
        self.app = Flask(__name__)
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.current_signal: Optional[Dict[str, Any]] = None
        self.is_monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None
        self._setup_routes()
        self._setup_socket_events()

    def _strategy_profile(self, min_rr: float) -> StrategyProfile:
        return StrategyProfile(
            entry_timeframes=["M5", "M15"],
            london_entry_hours=[7, 8, 9],
            min_rr=min_rr,
        )

    def _create_analyzer(
        self,
        symbol: str,
        timeframe: str,
        bars: int,
        min_rr: float,
        setup_focus: str,
    ) -> None:
        self.symbol = symbol.upper()
        self.timeframe = timeframe.upper()
        self.bars = bars
        self.backtest_bars = int(bars)
        self.min_rr = float(min_rr)
        self.setup_focus = str(setup_focus or "").strip()
        self.model_path = ForexMT5Analyzer.timeframe_model_path(str(MODEL_DIR), self.symbol, self.timeframe)
        self.analyzer = ForexMT5Analyzer(
            self.symbol,
            self._timeframe_value(self.timeframe),
            self.bars,
            min_rr=self.min_rr,
            setup_focus=self.setup_focus,
            strategy_profile=self._strategy_profile(self.min_rr),
        )
        if self.news_json:
            self.analyzer.load_news_events(self.news_json)
        self.current_signal = None

    def _backtest_start(self) -> datetime:
        return datetime.now() - timedelta(days=self.backtest_days)

    @staticmethod
    def _timeframe_value(label: str) -> int:
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        return timeframe_map.get(label.upper(), mt5.TIMEFRAME_H1)

    def _load_model_if_available(self) -> None:
        if self.model_path and self.model_path.strip():
            try:
                self.analyzer.load_ml_model(self.model_path)
            except Exception:
                pass

    def _apply_runtime_settings(
        self,
        min_rr: Optional[float] = None,
        setup_focus: Optional[str] = None,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        backtest_days: Optional[int] = None,
        backtest_bars: Optional[int] = None,
        backtest_session_only: Optional[bool] = None,
        backtest_session_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        next_symbol = str(symbol).strip() if symbol not in (None, "") else self.symbol
        next_timeframe = str(timeframe).strip() if timeframe not in (None, "") else self.timeframe
        next_min_rr = float(min_rr) if min_rr is not None else self.min_rr
        next_setup_focus = str(setup_focus).strip() if setup_focus is not None else self.setup_focus
        next_backtest_days = int(backtest_days) if backtest_days is not None else self.backtest_days
        next_backtest_bars = int(backtest_bars) if backtest_bars is not None else self.backtest_bars
        next_backtest_session_only = (
            bool(backtest_session_only) if backtest_session_only is not None else self.backtest_session_only
        )
        next_backtest_session_filter = (
            str(backtest_session_filter).strip() if backtest_session_filter is not None else self.backtest_session_filter
        ) or "all"
        self._create_analyzer(next_symbol, next_timeframe, next_backtest_bars, next_min_rr, next_setup_focus)
        self.backtest_days = max(1, next_backtest_days)
        self.backtest_bars = max(1, next_backtest_bars)
        self.backtest_session_only = next_backtest_session_only
        self.backtest_session_filter = next_backtest_session_filter
        self.current_signal = None
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "min_rr": self.min_rr,
            "setup_focus": self.setup_focus,
            "backtest_days": self.backtest_days,
            "backtest_bars": self.backtest_bars,
            "backtest_session_only": self.backtest_session_only,
            "backtest_session_filter": self.backtest_session_filter,
        }

    def _refresh_signal(self, retrain: bool = False) -> Dict[str, Any]:
        self._load_model_if_available()
        if retrain:
            self.analyzer.connect()
            try:
                self.analyzer.retrain_recent_model(
                    timeframe_label=self.timeframe,
                    model_dir=str(MODEL_DIR),
                    months=4,
                    cycles=1,
                )
                self._load_model_if_available()
            finally:
                self.analyzer.disconnect()
        signal = self.analyzer.run()
        self.analyzer.log_live_signal(signal, self.signal_log)
        ForexMT5Analyzer.update_logged_signal_outcomes(self.signal_log, journal_path=self.outcome_journal)
        ForexMT5Analyzer.export_live_log_csv(self.signal_log, str(DATA_DIR / "live_signals.csv"))
        ForexMT5Analyzer.export_outcome_journal_csv(self.outcome_journal, str(DATA_DIR / "outcome_journal.csv"))
        self.current_signal = self._signal_to_dict(signal)
        return self.current_signal

    def _setup_routes(self) -> None:
        @self.app.route("/")
        def index():
            return render_template("dashboard.html", symbol=self.symbol, timeframe=self.timeframe, mode="Live MT5")

        @self.app.route("/api/signal")
        def get_signal():
            try:
                if not self.current_signal:
                    return jsonify(self._refresh_signal())
                return jsonify(self.current_signal)
            except Exception as exc:
                return jsonify({"error": str(exc)}), 500

        @self.app.route("/api/chart-data")
        def chart_data():
            try:
                self.analyzer.connect()
                try:
                    self.analyzer.load_data()
                    self.analyzer.detect_sessions()
                    self.analyzer.calculate_volume_profile()
                finally:
                    self.analyzer.disconnect()
                df = self.analyzer.df.tail(100)
                return jsonify(
                    {
                        "times": [t.isoformat() for t in df["time"]],
                        "opens": df["open"].tolist(),
                        "highs": df["high"].tolist(),
                        "lows": df["low"].tolist(),
                        "closes": df["close"].tolist(),
                        "volumes": df["tick_volume"].tolist(),
                        "sessions": df["session"].tolist(),
                        "levels": {
                            "vah": self.analyzer.profile.vah if self.analyzer.profile else None,
                            "val": self.analyzer.profile.val if self.analyzer.profile else None,
                            "poc": self.analyzer.profile.poc if self.analyzer.profile else None,
                            "asian_high": self.analyzer.session_markers.get("Asian High"),
                            "asian_low": self.analyzer.session_markers.get("Asian Low"),
                        },
                    }
                )
            except Exception as exc:
                return jsonify({"error": str(exc)}), 500

        @self.app.route("/api/backtest")
        def get_backtest():
            try:
                self.analyzer.connect()
                try:
                    self.analyzer.load_data(
                        date_from=self._backtest_start(),
                        date_to=datetime.now(),
                        bars=None,
                    )
                    results = self.analyzer.backtest(
                        session_only=self.backtest_session_only,
                        session_filter=self.backtest_session_filter,
                    )
                finally:
                    self.analyzer.disconnect()
                result_dicts = [self._backtest_result_to_dict(item) for item in results]
                return jsonify(
                    {
                        "results": result_dicts,
                        "summary": self._backtest_summary(result_dicts),
                    }
                )
            except Exception as exc:
                return jsonify({"error": str(exc)}), 500

        @self.app.route("/api/optimize", methods=["POST"])
        def optimize_strategy():
            payload = request.get_json(silent=True) or {}
            cycles = int(payload.get("cycles", 5))
            target_win_rate = float(payload.get("target_win_rate", 55.0))
            target_rr = float(payload.get("target_rr", 1.8))
            self.analyzer.strategy_profile.target_win_rate = target_win_rate
            self.analyzer.strategy_profile.target_avg_rr = target_rr
            try:
                self.analyzer.connect()
                try:
                    self.analyzer.load_data()
                    report = self.analyzer.optimize_strategy(
                        model_path=self.model_path,
                        cycles=cycles,
                    )
                finally:
                    self.analyzer.disconnect()
                return jsonify(ForexMT5Analyzer.optimization_report_to_dict(report))
            except Exception as exc:
                return jsonify({"error": str(exc)}), 500

        @self.app.route("/api/analytics")
        def get_analytics():
            ForexMT5Analyzer.update_logged_signal_outcomes(self.signal_log, journal_path=self.outcome_journal)
            return jsonify(ForexMT5Analyzer.live_log_summary(self.signal_log))

        @self.app.route("/api/outcome-journal")
        def get_outcome_journal():
            ForexMT5Analyzer.update_logged_signal_outcomes(self.signal_log, journal_path=self.outcome_journal)
            return jsonify(ForexMT5Analyzer.live_log_summary(self.outcome_journal))

        @self.app.route("/api/settings", methods=["GET", "POST"])
        def settings():
            if request.method == "POST":
                payload = request.get_json(silent=True) or {}
                settings = self._apply_runtime_settings(
                    min_rr=payload.get("min_rr", self.min_rr),
                    setup_focus=payload.get("setup_focus", self.setup_focus),
                    symbol=payload.get("symbol", self.symbol),
                    timeframe=payload.get("timeframe", self.timeframe),
                    backtest_days=payload.get("backtest_days", self.backtest_days),
                    backtest_bars=payload.get("backtest_bars", self.backtest_bars),
                    backtest_session_only=payload.get("backtest_session_only", self.backtest_session_only),
                    backtest_session_filter=payload.get("backtest_session_filter", self.backtest_session_filter),
                )
                return jsonify(settings)
            return jsonify(
                {
                    "symbol": self.symbol,
                    "timeframe": self.timeframe,
                    "min_rr": self.min_rr,
                    "setup_focus": self.setup_focus,
                    "backtest_days": self.backtest_days,
                    "backtest_bars": self.backtest_bars,
                    "backtest_session_only": self.backtest_session_only,
                    "backtest_session_filter": self.backtest_session_filter,
                }
            )

    def _setup_socket_events(self) -> None:
        @self.socketio.on("connect")
        def handle_connect():
            emit("status", {"message": "Connected to Forex Analyzer (Live MT5)"})

        @self.socketio.on("start_monitoring")
        def handle_start_monitoring(data):
            interval = int(data.get("interval", 30))
            if not self.is_monitoring:
                self.is_monitoring = True
                self.monitor_thread = threading.Thread(target=self._monitor_loop, args=(interval,), daemon=True)
                self.monitor_thread.start()
                emit("status", {"message": f"Started monitoring every {interval}s"})

        @self.socketio.on("stop_monitoring")
        def handle_stop_monitoring():
            self.is_monitoring = False
            emit("status", {"message": "Stopped monitoring"})

        @self.socketio.on("refresh_signal")
        def handle_refresh_signal():
            try:
                emit("signal_update", self._refresh_signal())
            except Exception as exc:
                emit("error", {"message": str(exc)})

        @self.socketio.on("retrain_model")
        def handle_retrain_model():
            try:
                emit("signal_update", self._refresh_signal(retrain=True))
                emit("status", {"message": "Retrained recent model and refreshed signal"})
            except Exception as exc:
                emit("error", {"message": str(exc)})

        @self.socketio.on("update_settings")
        def handle_update_settings(data):
            try:
                settings = self._apply_runtime_settings(
                    min_rr=data.get("min_rr", self.min_rr),
                    setup_focus=data.get("setup_focus", self.setup_focus),
                    symbol=data.get("symbol", self.symbol),
                    timeframe=data.get("timeframe", self.timeframe),
                    backtest_days=data.get("backtest_days", self.backtest_days),
                    backtest_bars=data.get("backtest_bars", self.backtest_bars),
                    backtest_session_only=data.get("backtest_session_only", self.backtest_session_only),
                    backtest_session_filter=data.get("backtest_session_filter", self.backtest_session_filter),
                )
                emit("settings_update", settings)
                emit("signal_update", self._refresh_signal())
                emit("status", {"message": "Updated runtime settings"})
            except Exception as exc:
                emit("error", {"message": str(exc)})

    def _monitor_loop(self, interval: int) -> None:
        while self.is_monitoring:
            try:
                signal = self._refresh_signal()
                self.socketio.emit("signal_update", signal)
                self.socketio.emit("analytics_update", ForexMT5Analyzer.live_log_summary(self.signal_log))
                time.sleep(interval)
            except Exception as exc:
                self.socketio.emit("error", {"message": f"Monitoring error: {exc}"})
                time.sleep(5)

    @staticmethod
    def _signal_to_dict(signal: SetupSignal) -> Dict[str, Any]:
        return {
            "bias": signal.bias,
            "setup_type": signal.setup_type,
            "grade": signal.grade,
            "recommended": signal.recommended,
            "entry_zone": signal.entry_zone,
            "stop_loss": signal.stop_loss,
            "targets": signal.targets,
            "active_levels": signal.active_levels,
            "session_info": signal.session_info,
            "price_position": signal.price_position,
            "liquidity_zones": signal.liquidity_zones,
            "ml_score": signal.ml_score,
            "analysis_context": signal.analysis_context,
            "notes": signal.notes,
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def _backtest_result_to_dict(result: Any) -> Dict[str, Any]:
        analysis_context = result.signal.analysis_context or {}
        smc = analysis_context.get("smc", {}) if isinstance(analysis_context, dict) else {}
        return {
            "time": result.time.isoformat(),
            "setup_type": result.signal.setup_type,
            "grade": result.signal.grade,
            "win": result.win,
            "rr": result.rr,
            "hit_level": result.hit_level,
            "recommended": result.signal.recommended,
            "bias": result.signal.bias,
            "entry_zone": result.signal.entry_zone,
            "stop_loss": result.signal.stop_loss,
            "targets": result.signal.targets,
            "active_levels": result.signal.active_levels,
            "session_info": result.signal.session_info,
            "price_position": result.signal.price_position,
            "notes": result.signal.notes,
            "analysis_context": analysis_context,
            "setup_family": analysis_context.get("setup_family", "unknown"),
            "setup_tags": analysis_context.get("setup_tags", []),
            "smc_summary": {
                "bos": smc.get("bos", "none"),
                "choch": smc.get("choch", "none"),
                "premium_discount": smc.get("premium_discount", "n/a"),
                "liquidity_sweep": smc.get("liquidity_sweep", "none"),
                "order_block": smc.get("order_block"),
                "breaker_block": smc.get("breaker_block"),
                "fair_value_gap": smc.get("fair_value_gap"),
            },
        }

    @staticmethod
    def _backtest_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
        setup_breakdown: Dict[str, Dict[str, Any]] = {}
        family_breakdown: Dict[str, Dict[str, Any]] = {}
        quality_results = [item for item in results if item["grade"] in {"A", "B"}]
        total_results = len(results)
        for item in results:
            setup = item["setup_type"]
            family = item.get("setup_family", "unknown")
            bucket = setup_breakdown.setdefault(
                setup,
                {
                    "total": 0,
                    "wins": 0,
                    "losses": 0,
                    "pending": 0,
                    "a_count": 0,
                    "b_count": 0,
                    "c_count": 0,
                    "win_rate": 0.0,
                    "loss_rate": 0.0,
                    "share_of_setups": 0.0,
                },
            )
            bucket["total"] += 1
            bucket[f"{item['grade'].lower()}_count"] += 1
            if item["win"] is True:
                bucket["wins"] += 1
            elif item["win"] is False:
                bucket["losses"] += 1
            else:
                bucket["pending"] += 1

            family_bucket = family_breakdown.setdefault(
                family,
                {
                    "total": 0,
                    "wins": 0,
                    "losses": 0,
                    "pending": 0,
                    "win_rate": 0.0,
                    "share_of_setups": 0.0,
                },
            )
            family_bucket["total"] += 1
            if item["win"] is True:
                family_bucket["wins"] += 1
            elif item["win"] is False:
                family_bucket["losses"] += 1
            else:
                family_bucket["pending"] += 1

        quality_wins = sum(1 for item in quality_results if item["win"] is True)
        quality_losses = sum(1 for item in quality_results if item["win"] is False)
        quality_pending = sum(1 for item in quality_results if item["win"] is None)
        quality_decided = quality_wins + quality_losses

        for bucket in setup_breakdown.values():
            decided = bucket["wins"] + bucket["losses"]
            bucket["win_rate"] = (bucket["wins"] / decided * 100) if decided else 0.0
            bucket["loss_rate"] = (bucket["losses"] / decided * 100) if decided else 0.0
            bucket["share_of_setups"] = (bucket["total"] / total_results * 100) if total_results else 0.0

        for bucket in family_breakdown.values():
            decided = bucket["wins"] + bucket["losses"]
            bucket["win_rate"] = (bucket["wins"] / decided * 100) if decided else 0.0
            bucket["share_of_setups"] = (bucket["total"] / total_results * 100) if total_results else 0.0

        return {
            "setup_breakdown": setup_breakdown,
            "family_breakdown": family_breakdown,
            "quality": {
                "total": len(quality_results),
                "wins": quality_wins,
                "losses": quality_losses,
                "pending": quality_pending,
                "win_rate": (quality_wins / quality_decided * 100) if quality_decided else 0.0,
                "loss_rate": (quality_losses / quality_decided * 100) if quality_decided else 0.0,
                "share_of_all": (len(quality_results) / total_results * 100) if total_results else 0.0,
            },
        }

    def run(self, host: str = "0.0.0.0", port: int = 5000, debug: bool = False) -> None:
        print(f"Starting Forex Analyzer Web Dashboard on http://{host}:{port}")
        print(f"Monitoring {self.symbol} {self.timeframe}")
        self.socketio.run(self.app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Forex MT5 Web Dashboard")
    parser.add_argument("symbol", type=str, help="Symbol to analyze")
    parser.add_argument("timeframe", type=str, nargs="?", default="H1", help="Timeframe")
    parser.add_argument("--bars", type=int, default=300, help="Number of bars to load")
    parser.add_argument("--min-rr", type=float, default=1.2, help="Minimum reward-to-risk ratio required for a setup")
    parser.add_argument("--setup-focus", type=str, default="", help="Optional setup focus filter")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind to")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--news-json", type=str, default="", help="Optional JSON economic calendar file for news avoidance")
    args = parser.parse_args()
    dashboard = WebDashboard(args.symbol, args.timeframe, args.bars, args.min_rr, args.setup_focus, args.news_json)
    dashboard.run(args.host, args.port, args.debug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
