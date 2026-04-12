#!/usr/bin/env python3
"""Forex MT5 Analyzer using Smart Money Concepts, Volume Profile, VWAP, and session timing."""
from __future__ import annotations

import argparse
import json
import os
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import joblib
import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split


@dataclass
class VolumeProfile:
    vah: float
    val: float
    poc: float
    price_bins: pd.DataFrame


@dataclass
class SetupSignal:
    bias: str
    setup_type: str
    grade: str
    recommended: bool
    notes: str
    entry_zone: Tuple[float, float]
    stop_loss: float
    targets: Dict[str, float]
    active_levels: Dict[str, float]
    session_info: Dict[str, Any]
    price_position: str
    liquidity_zones: List[Dict[str, Any]]
    ml_score: Optional[float] = None
    analysis_context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BacktestResult:
    time: datetime
    signal: SetupSignal
    win: Optional[bool]
    rr: Optional[float]
    features: List[float] = field(default_factory=list)
    hit_level: Optional[str] = None


@dataclass
class LearningCycleReport:
    cycle: int
    validation_accuracy: float
    total_signals: int
    recommended_signals: int
    recommended_win_rate: float
    mistake_count: int


@dataclass
class WalkForwardWindowReport:
    timeframe_label: str
    window_index: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    training_signals: int
    testing_signals: int
    validation_accuracy: float
    recommended_signals: int
    recommended_win_rate: float
    overall_win_rate: float
    mistake_count: int
    note: str = ""
    mode: str = "ml"


@dataclass
class StrategyProfile:
    name: str = "asia_london_smc_vp"
    entry_timeframes: List[str] = field(default_factory=lambda: ["M5", "M15"])
    london_entry_hours: List[int] = field(default_factory=lambda: [7, 8, 9])
    active_sessions: List[str] = field(default_factory=lambda: ["London", "New York"])
    min_rr: float = 1.5
    target_win_rate: float = 55.0
    target_avg_rr: float = 1.8
    backtest_risk_pips: int = 25
    backtest_reward_pips: int = 50
    require_higher_tf_alignment: bool = True
    require_multi_tf_confluence: bool = True
    multi_timeframe_depth: int = 2
    require_strong_momentum: bool = True
    require_poc_proximity: bool = False
    allow_fvg_continuation: bool = True
    allow_breakout_setups: bool = True
    allow_reversal_setups: bool = True
    allow_countertrend_sweeps: bool = False
    value_area_near_threshold: float = 1.5
    zone_buffer_multiplier: float = 6.0
    risk_buffer_multiplier: float = 1.5
    use_fixed_pip_geometry: bool = False
    news_block_minutes_before: int = 30
    news_block_minutes_after: int = 30
    session_setup_preferences: Dict[str, List[str]] = field(
        default_factory=lambda: {
            "sweep_reversal": ["London", "New York"],
            "poc_continuation": ["London"],
            "value_area_break": ["London", "New York"],
            "value_area_rejection": ["London", "New York"],
            "val_retest": ["London", "New York"],
            "vah_retest": ["London", "New York"],
            "fvg_continuation": ["London", "New York"],
            "default": ["London"],
        }
    )
    setup_min_rrs: Dict[str, float] = field(
        default_factory=lambda: {
            "sweep_reversal": 1.1,
            "poc_continuation": 1.2,
            "value_area_break": 0.8,
            "value_area_rejection": 1.0,
            "val_retest": 1.2,
            "vah_retest": 1.2,
            "fvg_continuation": 1.5,
            "default": 1.2,
        }
    )
    preferred_setups: List[str] = field(
        default_factory=lambda: [
            "Liquidity Sweep Reversal",
            "POC Pullback Continuation",
            "VAL Retest Rejection",
            "VAH Retest Rejection",
            "Bullish FVG Continuation",
            "Bearish FVG Continuation",
            "VAH/VAL Break (Continuation)",
        ]
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "entry_timeframes": self.entry_timeframes,
            "london_entry_hours": self.london_entry_hours,
            "active_sessions": self.active_sessions,
            "min_rr": self.min_rr,
            "target_win_rate": self.target_win_rate,
            "target_avg_rr": self.target_avg_rr,
            "backtest_risk_pips": self.backtest_risk_pips,
            "backtest_reward_pips": self.backtest_reward_pips,
            "use_fixed_pip_geometry": self.use_fixed_pip_geometry,
            "require_higher_tf_alignment": self.require_higher_tf_alignment,
            "require_multi_tf_confluence": self.require_multi_tf_confluence,
            "multi_timeframe_depth": self.multi_timeframe_depth,
            "require_strong_momentum": self.require_strong_momentum,
            "require_poc_proximity": self.require_poc_proximity,
            "allow_fvg_continuation": self.allow_fvg_continuation,
            "allow_breakout_setups": self.allow_breakout_setups,
            "allow_reversal_setups": self.allow_reversal_setups,
            "allow_countertrend_sweeps": self.allow_countertrend_sweeps,
            "value_area_near_threshold": self.value_area_near_threshold,
            "zone_buffer_multiplier": self.zone_buffer_multiplier,
            "risk_buffer_multiplier": self.risk_buffer_multiplier,
            "news_block_minutes_before": self.news_block_minutes_before,
            "news_block_minutes_after": self.news_block_minutes_after,
            "session_setup_preferences": self.session_setup_preferences,
            "setup_min_rrs": self.setup_min_rrs,
            "preferred_setups": self.preferred_setups,
        }


@dataclass
class OptimizationCycleReport:
    cycle: int
    win_rate: float
    avg_rr: float
    recommended_win_rate: float
    recommended_count: int
    total_signals: int
    accepted: bool
    trade_analysis: Dict[str, Any]
    adjustments: List[str]
    strategy_profile: Dict[str, Any]


@dataclass
class OptimizationReport:
    symbol: str
    timeframe_label: str
    accepted: bool
    target_win_rate: float
    target_avg_rr: float
    best_cycle: int
    best_win_rate: float
    best_avg_rr: float
    best_profile: Dict[str, Any]
    cycles: List[OptimizationCycleReport] = field(default_factory=list)


@dataclass
class AdaptiveMonthReport:
    month_index: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    training_signals: int
    testing_signals: int
    validation_accuracy: float
    recommended_signals: int
    recommended_win_rate: float
    overall_win_rate: float
    avg_rr: float
    mistake_count: int
    accepted: bool
    adjustments: List[str] = field(default_factory=list)
    note: str = ""
    profile: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TradingModel:
    classifier: Optional[RandomForestClassifier] = None
    model_path: Optional[str] = None
    trained_at: Optional[str] = None
    training_samples: int = 0
    class_balance: Dict[str, int] = field(default_factory=dict)
    validation_score: float = 0.0

    def save(self, model_path: str) -> None:
        if self.classifier is None:
            raise RuntimeError("No classifier available to save")
        joblib.dump(self.classifier, model_path)
        self.model_path = model_path
        self._save_metadata(model_path)

    def load(self, model_path: str) -> None:
        self.classifier = joblib.load(model_path)
        self.model_path = model_path
        self._load_metadata(model_path)

    def predict_proba(self, features: List[float]) -> Optional[float]:
        if self.classifier is None:
            return None
        probabilities = self.classifier.predict_proba([features])
        return float(probabilities[0][1])

    @staticmethod
    def grade_from_probability(probability: float) -> str:
        if probability >= 0.70:
            return "A"
        if probability >= 0.55:
            return "B"
        return "C"

    @staticmethod
    def _metadata_path(model_path: str) -> str:
        return f"{model_path}.meta.json"

    def _save_metadata(self, model_path: str) -> None:
        payload = {
            "trained_at": self.trained_at,
            "training_samples": self.training_samples,
            "class_balance": self.class_balance,
            "validation_score": self.validation_score,
        }
        with open(self._metadata_path(model_path), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    def _load_metadata(self, model_path: str) -> None:
        metadata_path = self._metadata_path(model_path)
        if not os.path.exists(metadata_path):
            return
        with open(metadata_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        self.trained_at = payload.get("trained_at")
        self.training_samples = int(payload.get("training_samples", 0))
        self.class_balance = payload.get("class_balance", {})
        self.validation_score = float(payload.get("validation_score", 0.0))


@dataclass
class AlertManager:
    notify_b_grade: bool = False
    log_path: Optional[str] = None
    send_mt5_notification: bool = False
    send_mt5_mail: bool = False

    def _format_message(self, symbol: str, timeframe: str, signal: SetupSignal) -> str:
        header = f"[{datetime.now(timezone.utc).isoformat()}][{symbol} {timeframe}]"
        return (
            f"{header} {signal.grade}-grade alert: {signal.setup_type} | Bias={signal.bias} | "
            f"Entry={signal.entry_zone[0]:.5f}-{signal.entry_zone[1]:.5f} | SL={signal.stop_loss:.5f} | "
            f"Targets={{POC:{signal.targets['POC']:.5f}, VAH:{signal.targets['VAH']:.5f}, VAL:{signal.targets['VAL']:.5f}}}"
        )

    def send(self, symbol: str, timeframe: str, signal: SetupSignal) -> None:
        should_alert = signal.grade == "A" or (signal.grade == "B" and self.notify_b_grade)
        message = self._format_message(symbol, timeframe, signal)

        if should_alert:
            print(f"\n[ALERT] {message}")
            if self.log_path:
                self._write_log(message)
            if self.send_mt5_notification:
                self._send_mt5_notification(message)
            if self.send_mt5_mail:
                self._send_mt5_mail(message)
        else:
            print("\n[ALERT] No live alert sent. Signal is C-grade or B-grade alerts are disabled.")

    def _write_log(self, message: str) -> None:
        directory = os.path.dirname(self.log_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(self.log_path, "a", encoding="utf-8") as handle:
            handle.write(message + "\n")

    def _send_mt5_notification(self, message: str) -> None:
        initialized = mt5.initialize()
        if not initialized:
            print(f"[WARNING] MT5 notification failed to initialize: {mt5.last_error()}")
            return
        try:
            result = mt5.send_notification(message)
            if not result:
                print(f"[WARNING] MT5 notification failed: {mt5.last_error()}")
        finally:
            mt5.shutdown()

    def _send_mt5_mail(self, message: str) -> None:
        initialized = mt5.initialize()
        if not initialized:
            print(f"[WARNING] MT5 mail send failed to initialize: {mt5.last_error()}")
            return
        try:
            result = mt5.send_mail("Forex Alert", message)
            if not result:
                print(f"[WARNING] MT5 mail send failed: {mt5.last_error()}")
        finally:
            mt5.shutdown()


class ForexMT5Analyzer:
    SETUP_LIBRARY: Dict[str, Dict[str, Any]] = {
        "Liquidity Sweep Reversal": {"family": "sweep_reversal", "smc_tags": ["liquidity sweep", "reversal"]},
        "POC Pullback Continuation": {"family": "poc_continuation", "smc_tags": ["poc", "continuation"]},
        "VAH/VAL Break (Continuation)": {"family": "value_area_break", "smc_tags": ["breakout", "continuation"]},
        "VAH/VAL Break (Rejection)": {"family": "value_area_rejection", "smc_tags": ["value area", "reversal"]},
        "VAL Retest Rejection": {"family": "val_retest", "smc_tags": ["discount", "retest", "rejection"]},
        "VAH Retest Rejection": {"family": "vah_retest", "smc_tags": ["premium", "retest", "rejection"]},
        "Bullish FVG Continuation": {"family": "fvg_continuation", "smc_tags": ["fvg", "bullish", "continuation"]},
        "Bearish FVG Continuation": {"family": "fvg_continuation", "smc_tags": ["fvg", "bearish", "continuation"]},
    }

    def __init__(
        self,
        symbol: str,
        timeframe=mt5.TIMEFRAME_H1,
        bars: int = 300,
        min_rr: float = 1.2,
        setup_focus: str = "",
        strategy_profile: Optional[StrategyProfile] = None,
        news_events: Optional[List[Dict[str, Any]]] = None,
    ):
        self.symbol = symbol.upper()
        self.timeframe = timeframe
        self.bars = bars
        self.min_rr = min_rr
        self.setup_focus = setup_focus.strip().lower()
        self.df: Optional[pd.DataFrame] = None
        self.session_markers: Dict[str, Any] = {}
        self.profile: Optional[VolumeProfile] = None
        self.vwap: float = 0.0
        self.bias: str = "neutral"
        self.structure: str = "neutral"
        self.momentum: str = "neutral"
        self.in_trading_window: bool = False
        self.current_session: str = "unknown"
        self.current_time: Optional[datetime] = None
        self.price_position: str = "inside"
        self.liquidity_zones: List[Dict[str, Any]] = []
        self.model: Optional[TradingModel] = None
        self.market_regime: str = "unknown"
        self.atr: float = 0.0
        self.range_expansion: float = 0.0
        self.higher_timeframe_context: Dict[str, Any] = {}
        self.smc_context: Dict[str, Any] = {}
        self.strategy_profile = strategy_profile or StrategyProfile(min_rr=min_rr)
        self.news_events: List[Dict[str, Any]] = news_events or []

    @staticmethod
    def _price_tick(symbol: str) -> float:
        return 0.01 if symbol.endswith("JPY") else 0.0001

    @staticmethod
    def timeframe_label_from_value(timeframe: int) -> str:
        mapping = {
            mt5.TIMEFRAME_M1: "M1",
            mt5.TIMEFRAME_M5: "M5",
            mt5.TIMEFRAME_M15: "M15",
            mt5.TIMEFRAME_M30: "M30",
            mt5.TIMEFRAME_H1: "H1",
            mt5.TIMEFRAME_H4: "H4",
            mt5.TIMEFRAME_D1: "D1",
        }
        return mapping.get(timeframe, "H1")

    @classmethod
    def timeframe_minutes(cls, timeframe_label: str) -> int:
        mapping = {
            "M1": 1,
            "M5": 5,
            "M15": 15,
            "M30": 30,
            "H1": 60,
            "H4": 240,
            "D1": 1440,
        }
        return mapping.get(timeframe_label.upper(), 60)

    @classmethod
    def higher_timeframe_label(cls, timeframe_label: str) -> Optional[str]:
        mapping = {
            "M1": "M5",
            "M5": "M15",
            "M15": "H1",
            "M30": "H1",
            "H1": "H4",
            "H4": "D1",
        }
        return mapping.get(timeframe_label.upper())

    @classmethod
    def required_multi_tf_depth_for_timeframe(cls, timeframe_label: str) -> int:
        mapping = {
            "M1": 2,
            "M5": 2,
            "M15": 2,
            "M30": 2,
            "H1": 2,
            "H4": 1,
            "D1": 0,
        }
        return mapping.get(timeframe_label.upper(), 2)

    def set_strategy_profile(self, profile: StrategyProfile) -> None:
        self.strategy_profile = deepcopy(profile)
        self.min_rr = profile.min_rr

    def load_news_events(self, news_path: str) -> int:
        if not news_path or not os.path.exists(news_path):
            self.news_events = []
            return 0
        with open(news_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        events = payload if isinstance(payload, list) else payload.get("events", [])
        normalized: List[Dict[str, Any]] = []
        for event in events:
            timestamp = event.get("time") or event.get("timestamp")
            if not timestamp:
                continue
            event_time = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
            normalized.append(
                {
                    "time": event_time,
                    "currency": str(event.get("currency", "")).upper(),
                    "impact": str(event.get("impact", "high")).lower(),
                    "title": event.get("title") or event.get("name") or "Unnamed event",
                }
            )
        self.news_events = normalized
        return len(normalized)

    def active_news_event(self, at_time: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
        if not self.news_events:
            return None
        current_time = at_time or self.current_time
        if current_time is None:
            return None
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)
        before = timedelta(minutes=self.strategy_profile.news_block_minutes_before)
        after = timedelta(minutes=self.strategy_profile.news_block_minutes_after)
        for event in self.news_events:
            impact = str(event.get("impact", "")).lower()
            if impact not in {"high", "red", "medium"}:
                continue
            event_time = event["time"]
            if event_time.tzinfo is None:
                event_time = event_time.replace(tzinfo=timezone.utc)
            if event_time - before <= current_time <= event_time + after:
                return event
        return None

    @staticmethod
    def _round_price(price: float, tick: float) -> float:
        return round(round(price / tick) * tick, 5)

    @staticmethod
    def _session_name(dt: datetime) -> Optional[str]:
        hour = dt.hour
        if hour >= 22 or hour < 7:
            return "Asian"
        if 7 <= hour < 12:
            return "London"
        if 12 <= hour < 21:
            return "New York"
        return None

    @staticmethod
    def _assign_session_date(dt: datetime) -> datetime.date:
        if dt.hour >= 22:
            return (dt + timedelta(days=1)).date()
        return dt.date()

    def connect(self) -> None:
        if not mt5.initialize():
            raise ConnectionError(f"MT5 initialize failed: {mt5.last_error()}")

    def disconnect(self) -> None:
        mt5.shutdown()

    @staticmethod
    def _shift_months(dt: datetime, months: int) -> datetime:
        shifted = pd.Timestamp(dt) + pd.DateOffset(months=months)
        return shifted.to_pydatetime()

    def _prepare_dataframe(self, rates: Any, bars: Optional[int]) -> None:
        if rates is None or len(rates) == 0:
            raise RuntimeError(f"Unable to load history for {self.symbol}")
        self.df = pd.DataFrame(rates)
        self.df["time"] = pd.to_datetime(self.df["time"], unit="s", utc=True)
        if bars is not None:
            self.df = self.df.tail(bars)
        self.df = self.df.reset_index(drop=True)
        self.df["typical"] = (self.df["open"] + self.df["high"] + self.df["low"] + self.df["close"] ) / 4.0
        self.df["body"] = abs(self.df["close"] - self.df["open"])
        self.df["range"] = self.df["high"] - self.df["low"]
        self.df["upper_wick"] = self.df["high"] - self.df[["open", "close"]].max(axis=1)
        self.df["lower_wick"] = self.df[["open", "close"]].min(axis=1) - self.df["low"]
        self.df["session"] = self.df["time"].apply(self._session_name)
        self.df["session_date"] = self.df["time"].apply(self._assign_session_date)

    def load_data(
        self,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        bars: Optional[int] = None,
    ) -> None:
        utc_to = date_to or datetime.now(timezone.utc)
        utc_from = date_from or (utc_to - timedelta(days=14))
        resolved_bars = self.bars if bars is None and date_from is None and date_to is None else bars
        rates = mt5.copy_rates_range(self.symbol, self.timeframe, utc_from, utc_to)
        self._prepare_dataframe(rates, resolved_bars)

    def detect_sessions(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        current = self.df.iloc[-1]
        self.current_time = current["time"]
        self.current_session = self._session_name(self.current_time) or "unknown"
        active_sessions = set(self.strategy_profile.active_sessions or [])
        self.in_trading_window = self.current_session in active_sessions

        asian_session = self.df[self.df["session"] == "Asian"].copy()
        if asian_session.empty:
            raise RuntimeError("No Asian session data available in the loaded bars")
        latest_asian_date = asian_session["session_date"].max()
        asian_frame = asian_session[asian_session["session_date"] == latest_asian_date]
        self.session_markers = {
            "Asian High": float(asian_frame["high"].max()),
            "Asian Low": float(asian_frame["low"].min()),
            "Asia Start": asian_frame["time"].min(),
            "Asia End": asian_frame["time"].max(),
            "Session Date": latest_asian_date,
        }
        self.detect_liquidity_zones()

    def calculate_volume_profile(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        tick = self._price_tick(self.symbol)
        asian_mask = self.df["session"] == "Asian"
        if not asian_mask.any():
            raise RuntimeError("Asian session bars missing for volume profile")
        asian = self.df[asian_mask].copy()
        asian["price_bin"] = asian["close"].apply(lambda p: self._round_price(p, tick))
        volume_by_price = asian.groupby("price_bin", as_index=True)["tick_volume"].sum().reset_index()
        volume_by_price = volume_by_price.sort_values("price_bin").reset_index(drop=True)
        if volume_by_price.empty:
            raise RuntimeError("Volume profile calculation failed")

        poc_row = volume_by_price.loc[volume_by_price["tick_volume"].idxmax()]
        poc_price = float(poc_row["price_bin"])
        total_volume = volume_by_price["tick_volume"].sum()
        target_volume = total_volume * 0.70
        poc_index = int(volume_by_price[volume_by_price["price_bin"] == poc_price].index[0])

        left = poc_index
        right = poc_index
        cumulative = float(volume_by_price.loc[poc_index, "tick_volume"])
        while cumulative < target_volume and (left > 0 or right < len(volume_by_price) - 1):
            left_delta = float(volume_by_price.loc[left - 1, "tick_volume"]) if left > 0 else float("inf")
            right_delta = float(volume_by_price.loc[right + 1, "tick_volume"]) if right < len(volume_by_price) - 1 else float("inf")
            if left_delta <= right_delta:
                left -= 1
                cumulative += left_delta
            else:
                right += 1
                cumulative += right_delta

        vah = float(volume_by_price.loc[right, "price_bin"])
        val = float(volume_by_price.loc[left, "price_bin"])
        self.profile = VolumeProfile(vah=vah, val=val, poc=poc_price, price_bins=volume_by_price)

    def determine_price_position(self) -> None:
        if self.df is None or self.profile is None:
            self.price_position = "unknown"
            return
        close = float(self.df["close"].iloc[-1])
        if close > self.profile.vah:
            self.price_position = "above value"
        elif close < self.profile.val:
            self.price_position = "below value"
        else:
            self.price_position = "inside value"

    def calculate_vwap(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        self.df["cum_vol"] = self.df["tick_volume"].cumsum()
        self.df["cum_vtp"] = (self.df["typical"] * self.df["tick_volume"]).cumsum()
        self.df["vwap"] = self.df["cum_vtp"] / self.df["cum_vol"].replace(0, np.nan)
        self.vwap = float(self.df["vwap"].iloc[-1])
        close = float(self.df["close"].iloc[-1])
        self.bias = "bullish" if close > self.vwap else "bearish" if close < self.vwap else "neutral"

    def detect_market_regime(self) -> None:
        if self.df is None or len(self.df) < 20:
            self.market_regime = "unknown"
            self.atr = 0.0
            self.range_expansion = 0.0
            return
        recent = self.df.tail(20).copy()
        prev_close = recent["close"].shift(1)
        true_range = pd.concat(
            [
                recent["high"] - recent["low"],
                (recent["high"] - prev_close).abs(),
                (recent["low"] - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        self.atr = float(true_range.mean())
        baseline_range = float(recent["range"].iloc[:-1].mean()) if len(recent) > 1 else float(recent["range"].mean())
        current_range = float(recent["range"].iloc[-1])
        self.range_expansion = current_range / baseline_range if baseline_range else 1.0
        slope = float(recent["close"].iloc[-1] - recent["close"].iloc[0])
        normalized_slope = abs(slope) / self.atr if self.atr else 0.0
        if self.range_expansion > 1.5:
            self.market_regime = "expanding volatility"
        elif normalized_slope > 1.2:
            self.market_regime = "trending"
        elif self.atr < float(self.df["range"].tail(60).mean()) * 0.75:
            self.market_regime = "compressed volatility"
        else:
            self.market_regime = "ranging"

    def detect_smc_concepts(self) -> Dict[str, Any]:
        if self.df is None or self.profile is None:
            self.smc_context = {}
            return self.smc_context
        close = float(self.df["close"].iloc[-1])
        recent = self.df.tail(20).copy()
        recent_high = float(recent["high"].max())
        recent_low = float(recent["low"].min())
        bos = "bullish" if close > recent_high - self._price_tick(self.symbol) * 2 else "bearish" if close < recent_low + self._price_tick(self.symbol) * 2 else "none"
        choch = "bullish" if self.structure == "bullish" and self.bias == "bearish" else "bearish" if self.structure == "bearish" and self.bias == "bullish" else "none"
        dealing_range_mid = (self.session_markers.get("Asian High", close) + self.session_markers.get("Asian Low", close)) / 2.0
        premium_discount = "premium" if close > dealing_range_mid else "discount"
        liquidity_sweep = "high" if close > self.session_markers.get("Asian High", close) else "low" if close < self.session_markers.get("Asian Low", close) else "none"
        equal_highs = sum(1 for zone in self.liquidity_zones if zone["name"] == "Equal High")
        equal_lows = sum(1 for zone in self.liquidity_zones if zone["name"] == "Equal Low")
        order_block_hint = "bullish" if self.bias == "bullish" and premium_discount == "discount" else "bearish" if self.bias == "bearish" and premium_discount == "premium" else "none"
        latest_fvg = self.latest_fair_value_gap()
        order_block = self.latest_order_block()
        breaker_block = self.latest_breaker_block(order_block)
        self.smc_context = {
            "bos": bos,
            "choch": choch,
            "premium_discount": premium_discount,
            "liquidity_sweep": liquidity_sweep,
            "equal_highs": equal_highs,
            "equal_lows": equal_lows,
            "order_block_hint": order_block_hint,
            "fair_value_gap": latest_fvg,
            "order_block": order_block,
            "breaker_block": breaker_block,
        }
        return self.smc_context

    def latest_fair_value_gap(self) -> Optional[Dict[str, Any]]:
        if self.df is None or len(self.df) < 3:
            return None
        candidates: List[Dict[str, Any]] = []
        recent = self.df.tail(30).reset_index(drop=True)
        for i in range(2, len(recent)):
            first = recent.iloc[i - 2]
            third = recent.iloc[i]
            if float(third["low"]) > float(first["high"]):
                candidates.append(
                    {
                        "direction": "bullish",
                        "low": float(first["high"]),
                        "high": float(third["low"]),
                        "time": third["time"].isoformat(),
                    }
                )
            if float(third["high"]) < float(first["low"]):
                candidates.append(
                    {
                        "direction": "bearish",
                        "low": float(third["high"]),
                        "high": float(first["low"]),
                        "time": third["time"].isoformat(),
                    }
                )
        return candidates[-1] if candidates else None

    def latest_order_block(self) -> Optional[Dict[str, Any]]:
        if self.df is None or len(self.df) < 8:
            return None
        recent = self.df.tail(20).reset_index(drop=True)
        candidates: List[Dict[str, Any]] = []
        for i in range(1, len(recent) - 1):
            candle = recent.iloc[i]
            prev_candle = recent.iloc[i - 1]
            next_candle = recent.iloc[i + 1]
            is_bearish = float(candle["close"]) < float(candle["open"])
            is_bullish = float(candle["close"]) > float(candle["open"])
            next_expands_up = float(next_candle["close"]) > float(candle["high"])
            next_expands_down = float(next_candle["close"]) < float(candle["low"])

            if is_bearish and next_expands_up and float(prev_candle["close"]) <= float(candle["high"]):
                candidates.append(
                    {
                        "direction": "bullish",
                        "low": float(candle["low"]),
                        "high": float(candle["open"]),
                        "time": candle["time"].isoformat(),
                    }
                )
            if is_bullish and next_expands_down and float(prev_candle["close"]) >= float(candle["low"]):
                candidates.append(
                    {
                        "direction": "bearish",
                        "low": float(candle["close"]),
                        "high": float(candle["high"]),
                        "time": candle["time"].isoformat(),
                    }
                )
        return candidates[-1] if candidates else None

    def latest_breaker_block(self, order_block: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if self.df is None or order_block is None:
            return None
        close = float(self.df["close"].iloc[-1])
        if order_block["direction"] == "bullish" and close < order_block["low"]:
            return {
                "direction": "bearish",
                "from_order_block": order_block["time"],
                "low": order_block["low"],
                "high": order_block["high"],
            }
        if order_block["direction"] == "bearish" and close > order_block["high"]:
            return {
                "direction": "bullish",
                "from_order_block": order_block["time"],
                "low": order_block["low"],
                "high": order_block["high"],
            }
        return None

    def setup_metadata(self, setup_name: str) -> Dict[str, Any]:
        return self.SETUP_LIBRARY.get(setup_name, {"family": "unknown", "smc_tags": []})

    def setup_matches_focus(self, setup_name: str) -> bool:
        if not self.setup_focus:
            return True
        return self.setup_focus in setup_name.lower()

    def setup_session_preferences(self, setup_name: str, family: str) -> List[str]:
        profile_map = self.strategy_profile.session_setup_preferences
        normalized_setup = setup_name.replace(" (Continuation)", "").replace(" (Rejection)", "")
        normalized_setup = normalized_setup.lower().replace(" ", "_")
        normalized_family = family.lower().replace(" ", "_")
        if normalized_setup in profile_map:
            return profile_map[normalized_setup]
        if normalized_family in profile_map:
            return profile_map[normalized_family]
        return profile_map.get("default", ["London"])

    def setup_min_rr(self, family: str) -> float:
        profile_map = self.strategy_profile.setup_min_rrs
        normalized_family = family.lower().replace(" ", "_")
        return float(profile_map.get(normalized_family, profile_map.get("default", self.strategy_profile.min_rr)))

    def session_matches_setup(self, setup_name: str, family: str) -> Tuple[bool, str]:
        allowed_sessions = self.setup_session_preferences(setup_name, family)
        current_session = self.current_session or "unknown"
        if current_session == "unknown":
            return False, "No active session detected."
        if current_session in allowed_sessions:
            return True, f"{current_session} session aligns with {setup_name}."
        return False, f"{setup_name} is not preferred in {current_session} session; allowed: {', '.join(allowed_sessions)}."

    @staticmethod
    def compute_rr(entry_zone: Tuple[float, float], stop_loss: float, primary_target: float) -> Optional[float]:
        entry_price = sum(entry_zone) / 2.0
        reward = abs(primary_target - entry_price)
        risk = abs(entry_price - stop_loss)
        if risk == 0:
            return None
        return reward / risk

    def _higher_timeframe_snapshot(self, timeframe_label: str, lookback_days: int = 14) -> Dict[str, Any]:
        label_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        if timeframe_label not in label_map:
            return {"timeframe": timeframe_label, "bias": "unknown", "structure": "unknown", "market_regime": "unknown", "aligned": False}
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=lookback_days)
        rates = mt5.copy_rates_range(self.symbol, label_map[timeframe_label], start, end)
        if rates is None or len(rates) < 40:
            return {
                "timeframe": timeframe_label,
                "bias": "unknown",
                "structure": "unknown",
                "market_regime": "unknown",
                "aligned": False,
                "reason": "insufficient data",
            }
        higher = ForexMT5Analyzer(self.symbol, label_map[timeframe_label], bars=min(len(rates), 120))
        higher._prepare_dataframe(rates, bars=min(len(rates), 120))
        higher.calculate_vwap()
        higher.detect_structure()
        higher.detect_market_regime()
        higher.detect_sessions()
        higher.calculate_volume_profile()
        higher.detect_smc_concepts()
        return {
            "timeframe": timeframe_label,
            "bias": higher.bias,
            "structure": higher.structure,
            "market_regime": higher.market_regime,
            "price_position": higher.price_position,
            "aligned": higher.bias == self.bias and higher.bias != "neutral" and self.bias != "neutral",
            "smc": higher.smc_context,
        }

    def higher_timeframe_confirmation(self) -> Dict[str, Any]:
        timeframe_label = self.timeframe_label_from_value(self.timeframe)
        higher_label = self.higher_timeframe_label(timeframe_label)
        if higher_label is None:
            self.higher_timeframe_context = {}
            return self.higher_timeframe_context
        return self.multi_timeframe_confirmation()

    def multi_timeframe_confirmation(self, depth: Optional[int] = None) -> Dict[str, Any]:
        timeframe_label = self.timeframe_label_from_value(self.timeframe)
        required_depth = self.required_multi_tf_depth_for_timeframe(timeframe_label)
        max_depth = depth if depth is not None else max(required_depth, self.strategy_profile.multi_timeframe_depth)
        chain: List[Dict[str, Any]] = []
        current = self.higher_timeframe_label(timeframe_label)
        while current and len(chain) < max_depth:
            snapshot = self._higher_timeframe_snapshot(current)
            chain.append(snapshot)
            current = self.higher_timeframe_label(current)
        if not chain:
            self.higher_timeframe_context = {
                "timeframe": None,
                "bias": "unknown",
                "structure": "unknown",
                "market_regime": "unknown",
                "aligned": False,
                "chain": [],
                "confluence_score": 0.0,
                "required_depth": required_depth,
            }
            return self.higher_timeframe_context

        aligned_count = sum(1 for item in chain if item.get("aligned"))
        known_count = sum(1 for item in chain if item.get("bias") not in {None, "unknown"})
        conflicting_biases = {item.get("bias") for item in chain if item.get("bias") not in {None, "unknown"}}
        strongest = chain[0]
        confluence_score = (aligned_count / len(chain)) if chain else 0.0
        all_aligned = aligned_count >= required_depth and self.bias not in {"neutral", None}
        self.higher_timeframe_context = {
            "timeframe": strongest.get("timeframe"),
            "bias": strongest.get("bias", "unknown"),
            "structure": strongest.get("structure", "unknown"),
            "market_regime": strongest.get("market_regime", "unknown"),
            "aligned": all_aligned,
            "chain": chain,
            "confluence_score": round(confluence_score, 4),
            "known_timeframes": known_count,
            "bias_conflicts": len(conflicting_biases),
            "depth": len(chain),
            "required_depth": required_depth,
        }
        return self.higher_timeframe_context

    def detect_structure(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        pivots: List[Tuple[str, int, float]] = []
        for i in range(2, len(self.df) - 2):
            high = float(self.df.loc[i, "high"])
            low = float(self.df.loc[i, "low"])
            if high > float(self.df.loc[i - 1, "high"]) and high > float(self.df.loc[i - 2, "high"]) and high >= float(self.df.loc[i + 1, "high"]) and high >= float(self.df.loc[i + 2, "high"]):
                pivots.append(("high", i, high))
            if low < float(self.df.loc[i - 1, "low"]) and low < float(self.df.loc[i - 2, "low"]) and low <= float(self.df.loc[i + 1, "low"]) and low <= float(self.df.loc[i + 2, "low"]):
                pivots.append(("low", i, low))
        pivots = pivots[-10:]
        bull = 0
        bear = 0
        for idx in range(2, len(pivots)):
            prev = pivots[idx - 1]
            prev2 = pivots[idx - 2]
            current = pivots[idx]
            if prev[0] == "low" and current[0] == "low" and current[2] > prev[2] and prev[2] > prev2[2]:
                bull += 1
            if prev[0] == "high" and current[0] == "high" and current[2] < prev[2] and prev[2] < prev2[2]:
                bear += 1
        if bull >= 2 and bear == 0:
            self.structure = "bullish"
        elif bear >= 2 and bull == 0:
            self.structure = "bearish"
        else:
            self.structure = "ranging"

    def analyze_momentum(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        recent = self.df.tail(7).copy()
        recent["body_ratio"] = recent["body"] / recent["range"].replace(0, 1)
        avg_body = float(recent["body_ratio"].mean())
        wick_ratio = float((recent["upper_wick"] + recent["lower_wick"]).mean() / recent["range"].replace(0, 1).mean())
        avg_range = float(recent["range"].mean())
        current_range = float(recent["range"].iloc[-1])
        if avg_body > 0.55 and wick_ratio < 0.45 and current_range >= avg_range:
            self.momentum = "strong"
        elif avg_body < 0.35 or wick_ratio > 0.60:
            self.momentum = "weak"
        else:
            self.momentum = "mixed"

    def acceptance_rejection(self, level: float, direction: str) -> Dict[str, bool]:
        if self.df is None:
            return {"acceptance": False, "rejection": False}
        threshold = self._price_tick(self.symbol) * 3
        recent = self.df.tail(7).copy()
        closes = recent["close"].to_numpy()
        broke = closes > level if direction == "bullish" else closes < level
        accepted = bool(broke[-3:].all() and abs(closes[-1] - level) > threshold)
        returned = bool(any((closes < level) if direction == "bullish" else (closes > level)))
        opposite = bool(any(
            (recent.iloc[i]["close"] < recent.iloc[i]["open"] and direction == "bullish") or
            (recent.iloc[i]["close"] > recent.iloc[i]["open"] and direction == "bearish")
            for i in range(len(recent))
        ))
        rejected = bool(broke.any() and returned and opposite)
        return {"acceptance": accepted, "rejection": rejected}

    def poc_behavior(self) -> Dict[str, bool]:
        if self.df is None or self.profile is None:
            return {"support": False, "resistance": False, "first_touch": False}
        last_close = float(self.df["close"].iloc[-1])
        poc = self.profile.poc
        threshold = self._price_tick(self.symbol) * 3
        recent = self.df.tail(10).copy()
        closes = recent["close"].to_numpy()
        near_touch = abs(last_close - poc) <= threshold
        touch_count = int((abs(closes - poc) <= threshold).sum())
        if not near_touch:
            return {"support": False, "resistance": False, "first_touch": False}
        first_touch = touch_count == 1
        if last_close > poc:
            return {"support": True, "resistance": False, "first_touch": first_touch}
        return {"support": False, "resistance": True, "first_touch": first_touch}

    def detect_liquidity_zones(self) -> None:
        if self.df is None:
            self.liquidity_zones = []
            return
        tick = self._price_tick(self.symbol)
        tolerance = tick * 2
        zones: Dict[float, Dict[str, Any]] = {}

        if self.session_markers:
            zones[self.session_markers["Asian High"]] = {"name": "Asian High", "priority": 1, "type": "resistance", "price": self.session_markers["Asian High"]}
            zones[self.session_markers["Asian Low"]] = {"name": "Asian Low", "priority": 1, "type": "support", "price": self.session_markers["Asian Low"]}

        recent = self.df.tail(80).copy()
        for _, row in recent.iterrows():
            high = float(row["high"])
            low = float(row["low"])
            matched = False
            for level in list(zones.values()):
                if abs(high - level["price"]) <= tolerance and level["type"] == "resistance":
                    level["count"] = level.get("count", 1) + 1
                    matched = True
                    break
            if not matched:
                zones[high] = {"name": "Equal High", "priority": 2, "type": "resistance", "price": high, "count": 1}
            matched = False
            for level in list(zones.values()):
                if abs(low - level["price"]) <= tolerance and level["type"] == "support":
                    level["count"] = level.get("count", 1) + 1
                    matched = True
                    break
            if not matched:
                zones[low] = {"name": "Equal Low", "priority": 2, "type": "support", "price": low, "count": 1}

        if len(self.df) >= 48:
            previous = self.df.iloc[-48:-24]
            if not previous.empty:
                zones[float(previous["high"].max())] = {"name": "Previous High", "priority": 3, "type": "resistance", "price": float(previous["high"].max())}
                zones[float(previous["low"].min())] = {"name": "Previous Low", "priority": 3, "type": "support", "price": float(previous["low"].min())}

        pivots: List[Dict[str, Any]] = []
        for i in range(2, len(self.df) - 2):
            high = float(self.df.loc[i, "high"])
            low = float(self.df.loc[i, "low"])
            if high > float(self.df.loc[i - 1, "high"]) and high > float(self.df.loc[i - 2, "high"]) and high >= float(self.df.loc[i + 1, "high"]) and high >= float(self.df.loc[i + 2, "high"]):
                pivots.append({"name": "Minor Swing High", "priority": 4, "type": "resistance", "price": high})
            if low < float(self.df.loc[i - 1, "low"]) and low < float(self.df.loc[i - 2, "low"]) and low <= float(self.df.loc[i + 1, "low"]) and low <= float(self.df.loc[i + 2, "low"]):
                pivots.append({"name": "Minor Swing Low", "priority": 4, "type": "support", "price": low})
        for pivot in pivots[-6:]:
            zones[pivot["price"]] = pivot

        self.liquidity_zones = sorted(zones.values(), key=lambda zone: (zone["priority"], abs(float(self.df["close"].iloc[-1]) - zone["price"])))

    def get_nearest_liquidity_zone(self, price: float, max_distance: float) -> Optional[Dict[str, Any]]:
        best = None
        best_dist = float("inf")
        for zone in self.liquidity_zones:
            distance = abs(price - zone["price"])
            if distance <= max_distance and distance < best_dist:
                best = zone
                best_dist = distance
        return best

    def signal_features(self, signal: SetupSignal) -> List[float]:
        close = float(self.df["close"].iloc[-1]) if self.df is not None else 0.0
        levels = signal.active_levels
        direction = 1 if signal.bias == "bullish" else -1 if signal.bias == "bearish" else 0
        structure = 1 if signal.setup_type.startswith("POC") or signal.setup_type.startswith("VAH") else 0
        momentum = 1 if self.momentum == "strong" else -1 if self.momentum == "weak" else 0
        pos = 1 if signal.price_position == "above value" else -1 if signal.price_position == "below value" else 0
        zone_delta = self._price_tick(self.symbol) * 6
        target_dist = abs(self.determine_primary_target(signal) - close)
        asian_high_dist = abs(close - levels["Asian High"])
        asian_low_dist = abs(close - levels["Asian Low"])
        near_vah = 1 if abs(close - levels["VAH"]) <= zone_delta * 1.5 else 0
        near_val = 1 if abs(close - levels["VAL"]) <= zone_delta * 1.5 else 0
        near_poc = 1 if abs(close - levels["POC"]) <= zone_delta * 1.5 else 0
        top_liquidity = self.liquidity_zones[0]["priority"] if self.liquidity_zones else 5
        day_of_week = self.current_time.weekday() if self.current_time is not None else 0
        higher_tf_aligned = 1 if self.higher_timeframe_context.get("aligned") else 0
        return [
            direction,
            structure,
            momentum,
            pos,
            int(self.in_trading_window),
            near_vah,
            near_val,
            near_poc,
            target_dist,
            len(self.liquidity_zones),
            top_liquidity,
            asian_high_dist,
            asian_low_dist,
            self.atr,
            self.range_expansion,
            day_of_week,
            higher_tf_aligned,
        ]

    @staticmethod
    def _grade_rank(grade: str) -> int:
        return {"A": 3, "B": 2, "C": 1}.get(grade, 0)

    def mistake_weight(self, result: BacktestResult) -> float:
        if result.win is None:
            return 1.0
        grade_rank = self._grade_rank(result.signal.grade)
        if result.win:
            return 1.0 + max(0, 3 - grade_rank)
        return 1.0 + max(0, grade_rank - 1)

    def summarize_backtest(self, results: List[BacktestResult]) -> Dict[str, Any]:
        decided = [result for result in results if result.win is not None]
        recommended = [result for result in decided if result.signal.recommended]
        wins = sum(1 for result in decided if result.win)
        avg_rr = float(np.nanmean([result.rr for result in decided if result.rr is not None])) if decided else 0.0
        mistakes = sum(
            1
            for result in decided
            if (result.signal.grade == "A" and result.win is False)
            or (result.signal.grade == "C" and result.win is True)
        )
        return {
            "total_signals": len(results),
            "recommended_signals": len(recommended),
            "recommended_win_rate": (
                sum(1 for result in recommended if result.win) / len(recommended) * 100
                if recommended
                else 0.0
            ),
            "overall_win_rate": (wins / len(decided) * 100) if decided else 0.0,
            "avg_rr": avg_rr,
            "mistake_count": mistakes,
        }

    @staticmethod
    def export_backtest_family_summary_csv(path: str, results: List[BacktestResult]) -> None:
        if not results:
            return
        family_stats: Dict[str, Dict[str, Any]] = {}
        total = len(results)
        for result in results:
            family = result.signal.analysis_context.get("setup_family", "unknown")
            bucket = family_stats.setdefault(
                family,
                {
                    "family": family,
                    "total": 0,
                    "wins": 0,
                    "losses": 0,
                    "pending": 0,
                    "recommended": 0,
                    "recommended_wins": 0,
                    "rr_sum": 0.0,
                    "rr_count": 0,
                },
            )
            bucket["total"] += 1
            if result.win is True:
                bucket["wins"] += 1
            elif result.win is False:
                bucket["losses"] += 1
            else:
                bucket["pending"] += 1
            if result.signal.recommended:
                bucket["recommended"] += 1
                if result.win is True:
                    bucket["recommended_wins"] += 1
            if result.rr is not None:
                bucket["rr_sum"] += float(result.rr)
                bucket["rr_count"] += 1

        rows: List[Dict[str, Any]] = []
        for family, bucket in sorted(family_stats.items(), key=lambda item: item[0]):
            decided = bucket["wins"] + bucket["losses"]
            recommended = bucket["recommended"]
            rows.append(
                {
                    "family": family,
                    "total": bucket["total"],
                    "wins": bucket["wins"],
                    "losses": bucket["losses"],
                    "pending": bucket["pending"],
                    "win_rate": round((bucket["wins"] / decided * 100) if decided else 0.0, 2),
                    "recommended": recommended,
                    "recommended_win_rate": round((bucket["recommended_wins"] / recommended * 100) if recommended else 0.0, 2),
                    "avg_rr": round((bucket["rr_sum"] / bucket["rr_count"]) if bucket["rr_count"] else 0.0, 4),
                    "share_of_all": round(bucket["total"] / total * 100 if total else 0.0, 2),
                }
            )
        frame = pd.DataFrame(rows)
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        frame.to_csv(path, index=False)

    def analyze_trade_history(self, results: List[BacktestResult]) -> Dict[str, Any]:
        decided = [result for result in results if result.win is not None]
        by_setup: Dict[str, Dict[str, Any]] = {}
        lossy_setups: List[str] = []
        strong_setups: List[str] = []
        blocker_counts = {
            "low_rr": 0,
            "htf_misalignment": 0,
            "weak_momentum": 0,
            "value_area_conflict": 0,
            "news_filtered": 0,
        }
        for result in decided:
            setup = result.signal.setup_type
            bucket = by_setup.setdefault(
                setup,
                {"trades": 0, "wins": 0, "losses": 0, "avg_rr": 0.0, "recommended": 0},
            )
            bucket["trades"] += 1
            bucket["wins"] += 1 if result.win else 0
            bucket["losses"] += 0 if result.win else 1
            bucket["recommended"] += 1 if result.signal.recommended else 0
            if result.rr is not None:
                bucket["avg_rr"] += result.rr
            context = result.signal.analysis_context
            if (context.get("rr_estimate") or 0) < self.strategy_profile.min_rr:
                blocker_counts["low_rr"] += 1
            if context.get("higher_timeframe", {}) and not context["higher_timeframe"].get("aligned", True):
                blocker_counts["htf_misalignment"] += 1
            if context.get("momentum_state") == "weak":
                blocker_counts["weak_momentum"] += 1
            if result.signal.price_position == "inside value":
                blocker_counts["value_area_conflict"] += 1

        for setup, bucket in by_setup.items():
            if bucket["trades"]:
                bucket["avg_rr"] = bucket["avg_rr"] / bucket["trades"]
                bucket["win_rate"] = bucket["wins"] / bucket["trades"] * 100
            else:
                bucket["win_rate"] = 0.0
            if bucket["trades"] >= 3 and bucket["win_rate"] < 45:
                lossy_setups.append(setup)
            if bucket["trades"] >= 3 and bucket["win_rate"] >= 55 and bucket["avg_rr"] >= self.strategy_profile.target_avg_rr * 0.8:
                strong_setups.append(setup)

        return {
            "by_setup": by_setup,
            "lossy_setups": sorted(lossy_setups),
            "strong_setups": sorted(strong_setups),
            "blockers": blocker_counts,
        }

    def suggest_strategy_adjustments(
        self,
        results: List[BacktestResult],
        trade_analysis: Dict[str, Any],
        profile: StrategyProfile,
    ) -> Tuple[StrategyProfile, List[str]]:
        adjusted = deepcopy(profile)
        adjustments: List[str] = []
        summary = self.summarize_backtest(results)
        strong_setups = trade_analysis.get("strong_setups", [])
        lossy_setups = trade_analysis.get("lossy_setups", [])
        blockers = trade_analysis.get("blockers", {})

        if summary["avg_rr"] < adjusted.target_avg_rr:
            adjusted.min_rr = round(min(adjusted.min_rr + 0.1, 3.0), 2)
            adjustments.append(f"Raised minimum RR filter to {adjusted.min_rr:.2f}.")
        elif summary["recommended_win_rate"] < adjusted.target_win_rate:
            adjusted.min_rr = round(max(1.1, adjusted.min_rr - 0.1), 2)
            adjustments.append(f"Relaxed minimum RR filter to {adjusted.min_rr:.2f} to recover frequency.")

        if blockers.get("htf_misalignment", 0) > max(2, len(results) // 6):
            adjusted.require_higher_tf_alignment = True
            adjustments.append("Kept higher-timeframe alignment mandatory due to misaligned losses.")

        if blockers.get("value_area_conflict", 0) > max(2, len(results) // 5):
            adjusted.require_poc_proximity = True
            adjustments.append("Required POC/value-area proximity to reduce inside-value noise.")

        if summary["recommended_win_rate"] < adjusted.target_win_rate and lossy_setups:
            adjusted.preferred_setups = [name for name in adjusted.preferred_setups if name not in set(lossy_setups)]
            adjustments.append("Removed underperforming setup families from preferred rotation.")

        if strong_setups:
            adjusted.preferred_setups = sorted(set(adjusted.preferred_setups).union(strong_setups))
            adjustments.append("Prioritized setup families that showed stronger historical performance.")

        if summary["recommended_win_rate"] < adjusted.target_win_rate and blockers.get("weak_momentum", 0) > 0:
            adjusted.require_strong_momentum = True
            adjustments.append("Required stronger momentum confirmation before entry.")

        if summary["avg_rr"] >= adjusted.target_avg_rr and summary["recommended_win_rate"] >= adjusted.target_win_rate:
            adjustments.append("Targets met; no further strategy tightening required.")

        adjusted.min_rr = round(adjusted.min_rr, 2)
        return adjusted, adjustments

    def optimize_strategy(
        self,
        model_path: str,
        cycles: int = 5,
        hours: Optional[List[int]] = None,
    ) -> OptimizationReport:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        working_profile = deepcopy(self.strategy_profile)
        best_profile = deepcopy(working_profile)
        best_cycle = 0
        best_win_rate = 0.0
        best_avg_rr = 0.0
        cycle_reports: List[OptimizationCycleReport] = []

        for cycle in range(1, cycles + 1):
            self.set_strategy_profile(working_profile)
            results = self.backtest(hours=hours or working_profile.london_entry_hours)
            if results:
                try:
                    self.train_model(results, model_path)
                    results = self.backtest(hours=hours or working_profile.london_entry_hours)
                except Exception:
                    pass
            summary = self.summarize_backtest(results)
            trade_analysis = self.analyze_trade_history(results)
            accepted = (
                summary["recommended_win_rate"] >= working_profile.target_win_rate
                and summary["avg_rr"] >= working_profile.target_avg_rr
                and summary["recommended_signals"] > 0
            )
            if (
                summary["recommended_win_rate"] > best_win_rate
                or (
                    abs(summary["recommended_win_rate"] - best_win_rate) < 0.01
                    and summary["avg_rr"] > best_avg_rr
                )
            ):
                best_profile = deepcopy(working_profile)
                best_cycle = cycle
                best_win_rate = summary["recommended_win_rate"]
                best_avg_rr = summary["avg_rr"]

            next_profile, adjustments = self.suggest_strategy_adjustments(results, trade_analysis, working_profile)
            cycle_reports.append(
                OptimizationCycleReport(
                    cycle=cycle,
                    win_rate=summary["overall_win_rate"],
                    avg_rr=summary["avg_rr"],
                    recommended_win_rate=summary["recommended_win_rate"],
                    recommended_count=summary["recommended_signals"],
                    total_signals=summary["total_signals"],
                    accepted=accepted,
                    trade_analysis=trade_analysis,
                    adjustments=adjustments,
                    strategy_profile=working_profile.to_dict(),
                )
            )
            if accepted:
                break
            working_profile = next_profile

        self.set_strategy_profile(best_profile)
        timeframe_label = self.timeframe_label_from_value(self.timeframe)
        return OptimizationReport(
            symbol=self.symbol,
            timeframe_label=timeframe_label,
            accepted=bool(cycle_reports and cycle_reports[-1].accepted),
            target_win_rate=best_profile.target_win_rate,
            target_avg_rr=best_profile.target_avg_rr,
            best_cycle=best_cycle,
            best_win_rate=best_win_rate,
            best_avg_rr=best_avg_rr,
            best_profile=best_profile.to_dict(),
            cycles=cycle_reports,
        )

    def adaptive_monthly_optimization(
        self,
        model_path: str,
        history_months: int = 12,
        train_months: int = 1,
        test_months: int = 1,
        learn_cycles: int = 1,
        hours: Optional[List[int]] = None,
    ) -> List[AdaptiveMonthReport]:
        if train_months < 1 or test_months < 1:
            raise RuntimeError("Train/test months must be at least 1")
        working_profile = deepcopy(self.strategy_profile)
        history_end = datetime.now(timezone.utc)
        history_start = self._shift_months(history_end, -history_months)
        month_cursor = history_start
        month_index = 1
        reports: List[AdaptiveMonthReport] = []

        while True:
            train_end = self._shift_months(month_cursor, train_months)
            test_end = self._shift_months(train_end, test_months)
            if test_end > history_end:
                break

            print(
                f"[Adaptive] month {month_index} "
                f"train={month_cursor.date()}->{train_end.date()} "
                f"test={train_end.date()}->{test_end.date()}"
            )

            training_analyzer = ForexMT5Analyzer(
                symbol=self.symbol,
                timeframe=self.timeframe,
                bars=self.bars,
                min_rr=working_profile.min_rr,
                setup_focus=self.setup_focus,
                strategy_profile=deepcopy(working_profile),
            )
            training_analyzer.news_events = deepcopy(self.news_events)
            try:
                training_analyzer.load_data(date_from=month_cursor, date_to=train_end, bars=None)
                trained_results, cycle_reports = training_analyzer.learn_from_backtest(
                    model_path=self._window_model_path(model_path, self.timeframe_label_from_value(self.timeframe), month_index),
                    cycles=learn_cycles,
                    hours=hours or working_profile.london_entry_hours,
                )
            except Exception as exc:
                trained_results = []
                cycle_reports = []
                training_note = f"Training failed: {exc}"
            else:
                training_note = ""

            testing_analyzer = ForexMT5Analyzer(
                symbol=self.symbol,
                timeframe=self.timeframe,
                bars=self.bars,
                min_rr=working_profile.min_rr,
                setup_focus=self.setup_focus,
                strategy_profile=deepcopy(working_profile),
            )
            testing_analyzer.news_events = deepcopy(self.news_events)
            testing_analyzer.model = training_analyzer.model
            testing_analyzer.load_data(date_from=train_end, date_to=test_end, bars=None)
            testing_results = testing_analyzer.backtest(hours=hours or working_profile.london_entry_hours)
            summary = testing_analyzer.summarize_backtest(testing_results)
            trade_analysis = testing_analyzer.analyze_trade_history(testing_results)
            accepted = (
                summary["recommended_win_rate"] >= working_profile.target_win_rate
                and summary["avg_rr"] >= working_profile.target_avg_rr
                and summary["recommended_signals"] > 0
            )
            next_profile, adjustments = testing_analyzer.suggest_strategy_adjustments(
                testing_results,
                trade_analysis,
                working_profile,
            )
            if accepted:
                next_profile = deepcopy(working_profile)
                adjustments.append("Monthly targets met; kept current profile.")

            reports.append(
                AdaptiveMonthReport(
                    month_index=month_index,
                    train_start=month_cursor,
                    train_end=train_end,
                    test_start=train_end,
                    test_end=test_end,
                    training_signals=len(trained_results),
                    testing_signals=summary["total_signals"],
                    validation_accuracy=cycle_reports[-1].validation_accuracy if cycle_reports else 0.0,
                    recommended_signals=summary["recommended_signals"],
                    recommended_win_rate=summary["recommended_win_rate"],
                    overall_win_rate=summary["overall_win_rate"],
                    avg_rr=summary["avg_rr"],
                    mistake_count=summary["mistake_count"],
                    accepted=accepted,
                    adjustments=adjustments,
                    note=training_note,
                    profile=working_profile.to_dict(),
                )
            )

            print(
                f"[Adaptive] month {month_index} complete | "
                f"recommended={summary['recommended_signals']} | "
                f"recommended win rate={summary['recommended_win_rate']:.1f}% | "
                f"avg RR={summary['avg_rr']:.2f}"
            )

            self.set_strategy_profile(next_profile)
            working_profile = next_profile
            if accepted:
                break
            month_cursor = test_end
            month_index += 1

        if not reports:
            raise RuntimeError("No monthly adaptive windows produced results")
        return reports

    def build_targets(self, active_setup: str, direction: str, levels: Dict[str, float]) -> Dict[str, float]:
        if active_setup.startswith("Liquidity Sweep Reversal"):
            if direction == "bullish":
                return {"First Target": levels["POC"], "Second Target": levels["VAH"], "Third Target": levels["Asian High"]}
            return {"First Target": levels["POC"], "Second Target": levels["VAL"], "Third Target": levels["Asian Low"]}
        if active_setup == "VAL Retest Rejection":
            return {"First Target": levels["POC"], "Second Target": levels["VAH"], "Third Target": levels["Asian High"]}
        if active_setup == "VAH Retest Rejection":
            return {"First Target": levels["POC"], "Second Target": levels["VAL"], "Third Target": levels["Asian Low"]}
        if active_setup.startswith("POC Pullback Continuation"):
            if direction == "bullish":
                return {"First Target": levels["VAH"], "Second Target": levels["Asian High"], "Third Target": levels["POC"]}
            return {"First Target": levels["VAL"], "Second Target": levels["Asian Low"], "Third Target": levels["POC"]}
        if active_setup == "Bullish FVG Continuation":
            return {"First Target": levels["VAH"], "Second Target": levels["Asian High"], "Third Target": levels["POC"]}
        if active_setup == "Bearish FVG Continuation":
            return {"First Target": levels["VAL"], "Second Target": levels["Asian Low"], "Third Target": levels["POC"]}
        if active_setup.startswith("VAH/VAL Break"):
            if direction == "bullish":
                return {"First Target": levels["Asian High"], "Second Target": levels["POC"], "Third Target": levels["VAH"]}
            return {"First Target": levels["Asian Low"], "Second Target": levels["POC"], "Third Target": levels["VAL"]}
        return {"POC": levels["POC"], "VAH": levels["VAH"], "VAL": levels["VAL"], "Asian High": levels["Asian High"], "Asian Low": levels["Asian Low"]}

    def target_candidates(self, active_setup: str, direction: str, levels: Dict[str, float]) -> List[Tuple[str, float]]:
        targets = self.build_targets(active_setup, direction, levels)
        if "First Target" in targets:
            return [(label, float(targets[label])) for label in ["First Target", "Second Target", "Third Target"] if label in targets]
        if direction == "bullish":
            ordered = [("VAH", targets.get("VAH")), ("POC", targets.get("POC")), ("Asian High", targets.get("Asian High")), ("VAL", targets.get("VAL")), ("Asian Low", targets.get("Asian Low"))]
        else:
            ordered = [("VAL", targets.get("VAL")), ("POC", targets.get("POC")), ("Asian Low", targets.get("Asian Low")), ("VAH", targets.get("VAH")), ("Asian High", targets.get("Asian High"))]
        return [(label, float(value)) for label, value in ordered if value is not None]

    def select_primary_target(
        self,
        active_setup: str,
        direction: str,
        levels: Dict[str, float],
        entry_zone: Tuple[float, float],
        stop_loss: float,
        min_rr: float,
    ) -> Tuple[str, float, Optional[float], bool, str]:
        candidates = self.target_candidates(active_setup, direction, levels)
        if not candidates:
            primary = levels["VAH"] if direction == "bullish" else levels["VAL"]
            rr = self.compute_rr(entry_zone, stop_loss, primary)
            return ("fallback", primary, rr, bool(rr is not None and rr >= min_rr), "Fallback target used.")
        scored: List[Tuple[float, str, float]] = []
        for label, target in candidates:
            rr = self.compute_rr(entry_zone, stop_loss, target)
            if rr is None:
                continue
            scored.append((rr, label, target))
        if not scored:
            label, target = candidates[0]
            rr = self.compute_rr(entry_zone, stop_loss, target)
            return (label, target, rr, bool(rr is not None and rr >= min_rr), "Fallback target used.")
        meeting = [item for item in scored if item[0] >= min_rr]
        if meeting:
            rr, label, target = max(meeting, key=lambda item: item[0])
            return (label, target, rr, True, f"Selected {label} to satisfy RR floor.")
        rr, label, target = max(scored, key=lambda item: item[0])
        return (label, target, rr, False, f"No target met RR floor; using best available target {label}.")

    def determine_primary_target(self, signal: SetupSignal) -> float:
        selected_target = signal.analysis_context.get("trade_plan", {}).get("selected_target")
        if isinstance(selected_target, (int, float)):
            return float(selected_target)
        if "First Target" in signal.targets:
            return signal.targets["First Target"]
        if signal.bias == "bullish":
            return signal.targets.get("VAH", signal.targets.get("POC", list(signal.targets.values())[0]))
        return signal.targets.get("VAL", signal.targets.get("POC", list(signal.targets.values())[0]))

    def evaluate_signal(self, signal: SetupSignal, index: int, lookahead_bars: int = 12) -> Tuple[Optional[bool], Optional[float], Optional[str]]:
        if self.df is None:
            return None, None, None
        if index >= len(self.df) - 1:
            return None, None, None
        tick = self._price_tick(self.symbol)
        spread_points = float(self.df.loc[index, "spread"]) if "spread" in self.df.columns else 0.0
        execution_cost = spread_points * tick * 0.5
        slippage = tick * 1.0
        entry_price = float(self.df.loc[index, "close"])
        stop = signal.stop_loss
        target = self.determine_primary_target(signal)
        direction = 1 if signal.bias == "bullish" else -1
        if direction == 1:
            entry_price += execution_cost + slippage
            target -= execution_cost
            stop += execution_cost
        else:
            entry_price -= execution_cost + slippage
            target += execution_cost
            stop -= execution_cost
        realized = None
        hit_level = None
        rr = None

        future = self.df.iloc[index + 1 : min(len(self.df), index + 1 + lookahead_bars)]
        for _, bar in future.iterrows():
            high = float(bar["high"])
            low = float(bar["low"])
            if direction == 1:
                target_hit = high >= target
                stop_hit = low <= stop
            else:
                target_hit = low <= target
                stop_hit = high >= stop
            if target_hit and stop_hit:
                if abs(high - target) < abs(low - stop):
                    realized = True if direction == 1 else True
                    hit_level = "target"
                else:
                    realized = False
                    hit_level = "stop"
                break
            if target_hit:
                realized = True
                hit_level = "target"
                break
            if stop_hit:
                realized = False
                hit_level = "stop"
                break

        if realized is not None:
            rr_distance = abs(target - entry_price)
            risk_distance = abs(entry_price - stop)
            rr = rr_distance / risk_distance if risk_distance != 0 else None
        return realized, rr, hit_level

    def analyze_at_index(self, index: int) -> Tuple["ForexMT5Analyzer", SetupSignal]:
        temp = deepcopy(self)
        temp.df = self.df.iloc[: index + 1].copy().reset_index(drop=True)
        temp.profile = None
        temp.session_markers = {}
        temp.vwap = 0.0
        temp.bias = "neutral"
        temp.structure = "neutral"
        temp.momentum = "neutral"
        temp.in_trading_window = False
        temp.current_session = "unknown"
        temp.current_time = None
        temp.price_position = "inside"
        temp.liquidity_zones = []

        temp.detect_sessions()
        temp.calculate_volume_profile()
        temp.determine_price_position()
        temp.calculate_vwap()
        temp.detect_structure()
        temp.analyze_momentum()
        temp.detect_market_regime()
        temp.detect_smc_concepts()
        return temp, temp.scan_setups()

    def build_training_dataset(self, results: List[BacktestResult]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        X: List[List[float]] = []
        y: List[int] = []
        weights: List[float] = []
        for result in results:
            if result.win is None or not result.features:
                continue
            X.append(result.features)
            y.append(1 if result.win else 0)
            weights.append(self.mistake_weight(result))
        return np.array(X), np.array(y), np.array(weights)

    def train_model(self, results: List[BacktestResult], model_path: str, test_size: float = 0.2) -> float:
        X, y, weights = self.build_training_dataset(results)
        if len(X) == 0:
            raise RuntimeError("No eligible training examples")
        if len(np.unique(y)) < 2:
            raise RuntimeError("Training data needs both winning and losing examples")
        indices = np.arange(len(X))
        train_idx, test_idx = train_test_split(indices, test_size=test_size, random_state=42, stratify=y)
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]
        w_train = weights[train_idx]
        classifier = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42)
        classifier.fit(X_train, y_train, sample_weight=w_train)
        class_balance = {
            "wins": int((y == 1).sum()),
            "losses": int((y == 0).sum()),
        }
        self.model = TradingModel(
            classifier=classifier,
            model_path=model_path,
            trained_at=datetime.now(timezone.utc).isoformat(),
            training_samples=len(X),
            class_balance=class_balance,
            validation_score=float(classifier.score(X_test, y_test)),
        )
        self.model.save(model_path)
        return self.model.validation_score

    def load_ml_model(self, model_path: str) -> None:
        model = TradingModel()
        model.load(model_path)
        self.model = model

    def apply_model(self, signal: SetupSignal) -> SetupSignal:
        if self.model is None or self.model.classifier is None:
            signal.analysis_context.setdefault("model_mode", "rule-only")
            return signal
        features = self.signal_features(signal)
        probability = self.model.predict_proba(features)
        if probability is None:
            signal.analysis_context.setdefault("model_mode", "rule-only")
            return signal
        prior_grade = signal.grade
        ml_grade = self.model.grade_from_probability(probability)
        signal.ml_score = probability
        confidence = abs(probability - 0.5) * 2
        disagreement = prior_grade != ml_grade
        signal.notes += f" ML grade={ml_grade} prob={probability:.2f}."
        signal.grade = ml_grade
        signal.recommended = ml_grade in ["A", "B"]
        if confidence < 0.20:
            signal.recommended = False
            signal.notes += " Low ML confidence; recommendation suppressed."
        if disagreement and confidence < 0.35:
            signal.recommended = False
            signal.notes += " Rule/ML disagreement under weak confidence; filtered."
        signal.analysis_context.update(
            {
                "model_mode": "ml-assisted",
                "rule_grade": prior_grade,
                "ml_grade": ml_grade,
                "ml_confidence": round(confidence, 4),
                "model_trained_at": self.model.trained_at,
                "training_samples": self.model.training_samples,
                "class_balance": self.model.class_balance,
            }
        )
        return signal

    def backtest(
        self,
        hours: Optional[List[int]] = None,
        session_only: bool = False,
        session_filter: Optional[str] = None,
    ) -> List[BacktestResult]:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        selected_session = str(session_filter or "").strip()
        if selected_session and selected_session.lower() != "all":
            selected_session = selected_session.title()
        if selected_session and selected_session.lower() != "all":
            hours = None
        elif session_only and hours is None:
            hours = self.strategy_profile.london_entry_hours
        results: List[BacktestResult] = []
        for i, row in self.df.iterrows():
            if selected_session and selected_session.lower() != "all" and row.get("session") != selected_session:
                continue
            if hours is not None and row["time"].hour not in hours:
                continue
            if i < 60:
                continue
            if self.active_news_event(row["time"]) is not None:
                continue
            temp, signal = self.analyze_at_index(i)
            if self.model is not None:
                temp.model = self.model
                signal = temp.apply_model(signal)
            if signal.setup_type != "None":
                win, rr, hit_level = self.evaluate_signal(signal, i)
                results.append(
                    BacktestResult(
                        time=row["time"],
                        signal=signal,
                        win=win,
                        rr=rr,
                        features=temp.signal_features(signal),
                        hit_level=hit_level,
                    )
                )
        return results

    def learn_from_backtest(
        self,
        model_path: str,
        cycles: int,
        hours: Optional[List[int]] = None,
        session_only: bool = False,
        session_filter: Optional[str] = None,
    ) -> Tuple[List[BacktestResult], List[LearningCycleReport]]:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        if cycles < 1:
            raise RuntimeError("Learning cycles must be at least 1")

        reports: List[LearningCycleReport] = []
        results = self.backtest(hours=hours, session_only=session_only, session_filter=session_filter)
        for cycle in range(1, cycles + 1):
            accuracy = self.train_model(results, model_path)
            results = self.backtest(hours=hours, session_only=session_only, session_filter=session_filter)
            summary = self.summarize_backtest(results)
            reports.append(
                LearningCycleReport(
                    cycle=cycle,
                    validation_accuracy=accuracy,
                    total_signals=summary["total_signals"],
                    recommended_signals=summary["recommended_signals"],
                    recommended_win_rate=summary["recommended_win_rate"],
                    mistake_count=summary["mistake_count"],
                )
            )
        return results, reports

    def walk_forward_backtest(
        self,
        timeframe_label: str,
        model_path: str,
        learn_cycles: int,
        train_months: int,
        test_months: int,
        total_months: int,
        checkpoint_dir: Optional[str] = None,
        resume: bool = False,
        hours: Optional[List[int]] = None,
        session_only: bool = False,
        session_filter: Optional[str] = None,
    ) -> List[WalkForwardWindowReport]:
        if train_months < 1 or test_months < 1 or total_months < (train_months + test_months):
            raise RuntimeError("Walk-forward months are invalid for the requested range")

        reports: List[WalkForwardWindowReport] = []
        checkpoint_path = self._checkpoint_path(checkpoint_dir, self.symbol, timeframe_label) if checkpoint_dir else None
        if resume and checkpoint_path and os.path.exists(checkpoint_path):
            reports = self.load_walk_forward_reports(checkpoint_path)
        history_end = datetime.now(timezone.utc)
        history_start = self._shift_months(history_end, -total_months)
        train_start = history_start
        window_index = 1

        if reports:
            last_report = max(reports, key=lambda item: item.window_index)
            window_index = last_report.window_index + 1
            train_start = last_report.test_end

        while True:
            train_end = self._shift_months(train_start, train_months)
            test_end = self._shift_months(train_end, test_months)
            if test_end > history_end:
                break

            print(
                f"[WalkForward] {timeframe_label} window {window_index} "
                f"train={train_start.date()}->{train_end.date()} "
                f"test={train_end.date()}->{test_end.date()}"
            )
            training_analyzer = ForexMT5Analyzer(self.symbol, self.timeframe, bars=self.bars)
            note = ""
            training_results: List[BacktestResult] = []
            cycle_reports: List[LearningCycleReport] = []
            mode = "ml"
            try:
                training_analyzer.load_data(date_from=train_start, date_to=train_end, bars=None)
                training_results, cycle_reports = training_analyzer.learn_from_backtest(
                    model_path=self._window_model_path(model_path, timeframe_label, window_index),
                    cycles=learn_cycles,
                    hours=hours,
                    session_only=session_only,
                    session_filter=session_filter,
                )
            except Exception as exc:
                note = str(exc)
                mode = "rule-only"
                if training_analyzer.df is not None:
                    training_results = training_analyzer.backtest(
                        hours=hours,
                        session_only=session_only,
                        session_filter=session_filter,
                    )

            testing_analyzer = ForexMT5Analyzer(self.symbol, self.timeframe, bars=self.bars)
            testing_analyzer.model = training_analyzer.model
            testing_analyzer.load_data(date_from=train_end, date_to=test_end, bars=None)
            testing_results = testing_analyzer.backtest(
                hours=hours,
                session_only=session_only,
                session_filter=session_filter,
            )
            summary = testing_analyzer.summarize_backtest(testing_results)
            latest_validation = cycle_reports[-1].validation_accuracy if cycle_reports else 0.0

            reports.append(
                WalkForwardWindowReport(
                    timeframe_label=timeframe_label,
                    window_index=window_index,
                    train_start=train_start,
                    train_end=train_end,
                    test_start=train_end,
                    test_end=test_end,
                    training_signals=len(training_results),
                    testing_signals=summary["total_signals"],
                    validation_accuracy=latest_validation,
                    recommended_signals=summary["recommended_signals"],
                    recommended_win_rate=summary["recommended_win_rate"],
                    overall_win_rate=summary["overall_win_rate"],
                    mistake_count=summary["mistake_count"],
                    note=note,
                    mode=mode,
                )
            )
            print(
                f"[WalkForward] {timeframe_label} window {window_index} complete | "
                f"mode={mode} | test signals={summary['total_signals']} | "
                f"recommended={summary['recommended_signals']} | "
                f"recommended win rate={summary['recommended_win_rate']:.1f}%"
            )
            if checkpoint_path:
                self.save_walk_forward_reports(checkpoint_path, reports)
                self.export_walk_forward_csv(
                    self._csv_path(checkpoint_dir, self.symbol, timeframe_label),
                    reports,
                )
            train_start = test_end
            window_index += 1

        if not reports:
            raise RuntimeError("No walk-forward windows produced results")
        return reports

    @staticmethod
    def _window_model_path(model_path: str, timeframe_label: str, window_index: int) -> str:
        root, ext = os.path.splitext(model_path)
        ext = ext or ".joblib"
        safe_tf = timeframe_label.lower()
        return f"{root}_{safe_tf}_window{window_index}{ext}"

    @staticmethod
    def _checkpoint_path(checkpoint_dir: Optional[str], symbol: str, timeframe_label: str) -> str:
        base_dir = checkpoint_dir or "."
        os.makedirs(base_dir, exist_ok=True)
        return os.path.join(base_dir, f"{symbol.lower()}_{timeframe_label.lower()}_walk_forward.json")

    @staticmethod
    def _csv_path(checkpoint_dir: Optional[str], symbol: str, timeframe_label: str) -> str:
        base_dir = checkpoint_dir or "."
        os.makedirs(base_dir, exist_ok=True)
        return os.path.join(base_dir, f"{symbol.lower()}_{timeframe_label.lower()}_walk_forward.csv")

    @staticmethod
    def _report_to_dict(report: WalkForwardWindowReport) -> Dict[str, Any]:
        return {
            "timeframe_label": report.timeframe_label,
            "window_index": report.window_index,
            "train_start": report.train_start.isoformat(),
            "train_end": report.train_end.isoformat(),
            "test_start": report.test_start.isoformat(),
            "test_end": report.test_end.isoformat(),
            "training_signals": report.training_signals,
            "testing_signals": report.testing_signals,
            "validation_accuracy": report.validation_accuracy,
            "recommended_signals": report.recommended_signals,
            "recommended_win_rate": report.recommended_win_rate,
            "overall_win_rate": report.overall_win_rate,
            "mistake_count": report.mistake_count,
            "note": report.note,
            "mode": report.mode,
        }

    @staticmethod
    def save_walk_forward_reports(path: str, reports: List[WalkForwardWindowReport]) -> None:
        payload = [ForexMT5Analyzer._report_to_dict(report) for report in reports]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    @staticmethod
    def load_walk_forward_reports(path: str) -> List[WalkForwardWindowReport]:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        reports: List[WalkForwardWindowReport] = []
        for item in payload:
            reports.append(
                WalkForwardWindowReport(
                    timeframe_label=item["timeframe_label"],
                    window_index=int(item["window_index"]),
                    train_start=datetime.fromisoformat(item["train_start"]),
                    train_end=datetime.fromisoformat(item["train_end"]),
                    test_start=datetime.fromisoformat(item["test_start"]),
                    test_end=datetime.fromisoformat(item["test_end"]),
                    training_signals=int(item["training_signals"]),
                    testing_signals=int(item["testing_signals"]),
                    validation_accuracy=float(item["validation_accuracy"]),
                    recommended_signals=int(item["recommended_signals"]),
                    recommended_win_rate=float(item["recommended_win_rate"]),
                    overall_win_rate=float(item["overall_win_rate"]),
                    mistake_count=int(item["mistake_count"]),
                    note=item.get("note", ""),
                    mode=item.get("mode", "ml"),
                )
            )
        return reports

    @staticmethod
    def export_walk_forward_csv(path: str, reports: List[WalkForwardWindowReport]) -> None:
        frame = pd.DataFrame([ForexMT5Analyzer._report_to_dict(report) for report in reports])
        frame.to_csv(path, index=False)

    @staticmethod
    def _adaptive_report_to_dict(report: AdaptiveMonthReport) -> Dict[str, Any]:
        return {
            "month_index": report.month_index,
            "train_start": report.train_start.isoformat(),
            "train_end": report.train_end.isoformat(),
            "test_start": report.test_start.isoformat(),
            "test_end": report.test_end.isoformat(),
            "training_signals": report.training_signals,
            "testing_signals": report.testing_signals,
            "validation_accuracy": report.validation_accuracy,
            "recommended_signals": report.recommended_signals,
            "recommended_win_rate": report.recommended_win_rate,
            "overall_win_rate": report.overall_win_rate,
            "avg_rr": report.avg_rr,
            "mistake_count": report.mistake_count,
            "accepted": report.accepted,
            "adjustments": " | ".join(report.adjustments),
            "note": report.note,
            "profile": json.dumps(report.profile),
        }

    @staticmethod
    def export_adaptive_monthly_csv(path: str, reports: List[AdaptiveMonthReport]) -> None:
        frame = pd.DataFrame([ForexMT5Analyzer._adaptive_report_to_dict(report) for report in reports])
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        frame.to_csv(path, index=False)

    @staticmethod
    def optimization_report_to_dict(report: OptimizationReport) -> Dict[str, Any]:
        return {
            "symbol": report.symbol,
            "timeframe_label": report.timeframe_label,
            "accepted": report.accepted,
            "target_win_rate": report.target_win_rate,
            "target_avg_rr": report.target_avg_rr,
            "best_cycle": report.best_cycle,
            "best_win_rate": report.best_win_rate,
            "best_avg_rr": report.best_avg_rr,
            "best_profile": report.best_profile,
            "cycles": [
                {
                    "cycle": item.cycle,
                    "win_rate": item.win_rate,
                    "avg_rr": item.avg_rr,
                    "recommended_win_rate": item.recommended_win_rate,
                    "recommended_count": item.recommended_count,
                    "total_signals": item.total_signals,
                    "accepted": item.accepted,
                    "trade_analysis": item.trade_analysis,
                    "adjustments": item.adjustments,
                    "strategy_profile": item.strategy_profile,
                }
                for item in report.cycles
            ],
        }

    def scan_setups(self) -> SetupSignal:
        if self.df is None or self.profile is None:
            raise RuntimeError("Analysis inputs not ready")
        profile = self.strategy_profile
        close = float(self.df["close"].iloc[-1])
        long_bias = self.bias == "bullish"
        levels = {
            "Asian High": self.session_markers["Asian High"],
            "Asian Low": self.session_markers["Asian Low"],
            "VAH": self.profile.vah,
            "VAL": self.profile.val,
            "POC": self.profile.poc,
        }
        zone_delta = self._price_tick(self.symbol) * profile.zone_buffer_multiplier
        entry_low = close - zone_delta
        entry_high = close + zone_delta
        active_setup = "No trade"
        grade = "C"
        recommended = False
        notes = "Conditions do not meet strict setup requirements."
        targets: Dict[str, float] = {}

        def is_near(level: float) -> bool:
            return abs(close - level) <= zone_delta * profile.value_area_near_threshold

        news_event = self.active_news_event()
        if news_event is not None:
            return SetupSignal(
                bias=self.bias,
                setup_type="None",
                grade="C",
                recommended=False,
                notes=(
                    f"Blocked by {news_event['impact']} impact news: "
                    f"{news_event['title']} ({news_event['currency']}) at {news_event['time'].isoformat()}."
                ),
                entry_zone=(entry_low, entry_high),
                stop_loss=close - zone_delta if long_bias else close + zone_delta,
                targets={"POC": levels["POC"], "VAH": levels["VAH"], "VAL": levels["VAL"], "Asian High": levels["Asian High"], "Asian Low": levels["Asian Low"]},
                active_levels=levels,
                session_info={"current_session": self.current_session, "in_trading_window": self.in_trading_window, "price_position": self.price_position},
                price_position=self.price_position,
                liquidity_zones=self.liquidity_zones,
                analysis_context={
                    "blocked_by_news": True,
                    "news_event": {
                        "title": news_event["title"],
                        "currency": news_event["currency"],
                        "impact": news_event["impact"],
                        "time": news_event["time"].isoformat(),
                    },
                    "strategy_profile": profile.to_dict(),
                },
            )

        if not self.in_trading_window:
            return SetupSignal(
                bias=self.bias,
                setup_type="None",
                grade="C",
                recommended=False,
                notes="Outside the London session active trading window; no trade.",
                entry_zone=(entry_low, entry_high),
                stop_loss=close - zone_delta if long_bias else close + zone_delta,
                targets={"POC": levels["POC"], "VAH": levels["VAH"], "VAL": levels["VAL"], "Asian High": levels["Asian High"], "Asian Low": levels["Asian Low"]},
                active_levels=levels,
                session_info={"current_session": self.current_session, "in_trading_window": self.in_trading_window, "price_position": self.price_position},
                price_position=self.price_position,
                liquidity_zones=self.liquidity_zones,
                analysis_context={"strategy_profile": profile.to_dict()},
            )

        lr_vah = self.acceptance_rejection(levels["VAH"], "bullish")
        lr_val = self.acceptance_rejection(levels["VAL"], "bearish")
        poc_reg = self.poc_behavior()
        latest_fvg = self.smc_context.get("fair_value_gap")

        if (
            profile.allow_reversal_setups
            and (profile.allow_countertrend_sweeps or self.structure in ["neutral", self.bias])
            and close > levels["Asian High"]
            and lr_vah["rejection"]
            and close < levels["VAH"] + zone_delta
        ):
            active_setup = "Liquidity Sweep Reversal"
            entry_low = levels["Asian High"]
            entry_high = min(close, levels["VAH"])
            notes = "Asian high swept then rejected near value area high."
        elif (
            profile.allow_reversal_setups
            and (profile.allow_countertrend_sweeps or self.structure in ["neutral", self.bias])
            and close < levels["Asian Low"]
            and lr_val["rejection"]
            and close > levels["VAL"] - zone_delta
        ):
            active_setup = "Liquidity Sweep Reversal"
            entry_low = max(close, levels["VAL"])
            entry_high = levels["Asian Low"]
            notes = "Asian low swept then rejected near value area low."

        if self.structure in ["bullish", "bearish"] and self.bias != "neutral" and is_near(levels["POC"]):
            direction = "bullish" if long_bias else "bearish"
            poc_accept = self.acceptance_rejection(levels["POC"], direction)
            if poc_accept["acceptance"] and (self.momentum == "strong" or not profile.require_strong_momentum):
                active_setup = "POC Pullback Continuation"
                entry_low = levels["POC"] - zone_delta if long_bias else levels["POC"] - zone_delta * 0.5
                entry_high = levels["POC"] + zone_delta if not long_bias else levels["POC"] + zone_delta * 0.5
                notes = "Strong trend bias with POC retest and reaction."

        if profile.allow_reversal_setups and long_bias and self.structure == "bullish" and is_near(levels["VAL"]) and close >= levels["VAL"]:
            if lr_val["rejection"] or self.smc_context.get("premium_discount") == "discount":
                active_setup = "VAL Retest Rejection"
                entry_low = max(levels["VAL"], close - zone_delta * 0.5)
                entry_high = levels["VAL"] + zone_delta
                notes = "Bullish retest and rejection from VAL in discount pricing."

        if profile.allow_reversal_setups and not long_bias and self.structure == "bearish" and is_near(levels["VAH"]) and close <= levels["VAH"]:
            if lr_vah["rejection"] or self.smc_context.get("premium_discount") == "premium":
                active_setup = "VAH Retest Rejection"
                entry_low = levels["VAH"] - zone_delta
                entry_high = min(levels["VAH"], close + zone_delta * 0.5)
                notes = "Bearish retest and rejection from VAH in premium pricing."

        if profile.allow_fvg_continuation and latest_fvg is not None and (self.momentum == "strong" or not profile.require_strong_momentum):
            gap_low = float(latest_fvg["low"])
            gap_high = float(latest_fvg["high"])
            in_gap = gap_low <= close <= gap_high
            if latest_fvg["direction"] == "bullish" and long_bias and self.structure == "bullish" and in_gap:
                active_setup = "Bullish FVG Continuation"
                entry_low = gap_low
                entry_high = gap_high
                notes = "Bullish fair value gap retest in trend continuation."
            elif latest_fvg["direction"] == "bearish" and not long_bias and self.structure == "bearish" and in_gap:
                active_setup = "Bearish FVG Continuation"
                entry_low = gap_low
                entry_high = gap_high
                notes = "Bearish fair value gap retest in trend continuation."

        if profile.allow_breakout_setups and (close > levels["VAH"] or close < levels["VAL"]):
            direction = "bullish" if close > levels["VAH"] else "bearish"
            level = levels["VAH"] if direction == "bullish" else levels["VAL"]
            lr = self.acceptance_rejection(level, direction)
            if lr["acceptance"]:
                active_setup = "VAH/VAL Break (Continuation)"
                entry_low = level if direction == "bullish" else close
                entry_high = close if direction == "bullish" else level
                notes = "Value area break accepted in the direction of bias."
            elif lr["rejection"]:
                active_setup = "VAH/VAL Break (Rejection)"
                entry_low = close if direction == "bullish" else level
                entry_high = level if direction == "bullish" else close
                notes = "Rejected value area break, reversal setup."

        if active_setup == "No trade":
            return SetupSignal(
                bias=self.bias,
                setup_type="None",
                grade="C",
                recommended=False,
                notes=notes,
                entry_zone=(entry_low, entry_high),
                stop_loss=close - zone_delta if long_bias else close + zone_delta,
                targets={"POC": levels["POC"], "VAH": levels["VAH"], "VAL": levels["VAL"], "Asian High": levels["Asian High"], "Asian Low": levels["Asian Low"]},
                active_levels=levels,
                session_info={"current_session": self.current_session, "in_trading_window": self.in_trading_window, "price_position": self.price_position},
                price_position=self.price_position,
                liquidity_zones=self.liquidity_zones,
                analysis_context={"smc": self.smc_context, "strategy_profile": profile.to_dict()},
            )

        setup_meta = self.setup_metadata(active_setup)
        session_allowed, session_note = self.session_matches_setup(active_setup, setup_meta["family"])

        direction = "bullish" if long_bias else "bearish"
        targets = self.build_targets(active_setup, direction, levels)
        nearest_zone = self.get_nearest_liquidity_zone(close, zone_delta * 2)
        if nearest_zone is not None:
            notes += f" Nearest liquidity: {nearest_zone['name']} @ {nearest_zone['price']:.5f}."

        confluences = 0
        if self.in_trading_window:
            confluences += 1
        if self.momentum == "strong":
            confluences += 1
        if self.structure == self.bias and self.bias != "neutral":
            confluences += 1
        if active_setup != "No trade":
            confluences += 1
        if self.price_position != "inside value":
            confluences += 1
        if any(is_near(level) for level in levels.values()):
            confluences += 1
        if poc_reg["first_touch"]:
            confluences += 1
        if (poc_reg["support"] and long_bias) or (poc_reg["resistance"] and not long_bias):
            confluences += 1
        if any(abs(close - zone["price"]) <= zone_delta * profile.value_area_near_threshold for zone in self.liquidity_zones[:3]):
            confluences += 1
        if (self.price_position == "above value" and long_bias) or (self.price_position == "below value" and not long_bias):
            confluences += 1
        if session_allowed:
            confluences += 1
        if self.higher_timeframe_context.get("aligned"):
            confluences += 1
        confluence_score = float(self.higher_timeframe_context.get("confluence_score", 0.0) or 0.0)
        if confluence_score >= 1.0:
            confluences += 1
        elif confluence_score >= 0.5:
            confluences += 0.5

        if confluences >= 6:
            grade = "A"
            recommended = True
        elif confluences >= 4:
            grade = "B"
            recommended = self.in_trading_window
        else:
            grade = "C"
            recommended = False
            notes = "Signal exists, but confirmations are insufficient for a trade."

        if self.market_regime == "compressed volatility" and active_setup.startswith("VAH/VAL Break"):
            recommended = False
            grade = "C"
            notes += " Breakout filtered in compressed-volatility regime."
        if self.higher_timeframe_context:
            chain = self.higher_timeframe_context.get("chain", [])
            chain_biases = [item.get("bias", "unknown") for item in chain if item.get("bias") not in {None, "unknown"}]
            if profile.require_multi_tf_confluence and chain and self.bias != "neutral":
                if not self.higher_timeframe_context.get("aligned", False):
                    recommended = False
                    if grade == "A":
                        grade = "B"
                    elif grade == "B":
                        grade = "C"
                    if len(chain_biases) and chain_biases.count(self.bias) != len(chain_biases):
                        notes += (
                            f" Multi-timeframe confluence filtered the setup. Chain biases: "
                            f"{', '.join(chain_biases) or 'unknown'}."
                        )
                elif self.higher_timeframe_context.get("confluence_score", 0.0) < 1.0:
                    recommended = False if profile.require_higher_tf_alignment else recommended
                    if grade == "A":
                        grade = "B"
                    notes += (
                        f" Partial multi-timeframe confluence only ({self.higher_timeframe_context.get('confluence_score', 0.0):.2f})."
                    )
            elif profile.require_higher_tf_alignment and not self.higher_timeframe_context.get("aligned", False):
                recommended = False
                if grade == "A":
                    grade = "B"
                elif grade == "B":
                    grade = "C"
                notes += (
                    f" Higher timeframe {self.higher_timeframe_context.get('timeframe')} bias "
                    f"{self.higher_timeframe_context.get('bias')} not aligned."
                )

        stop_loss = entry_low - zone_delta * profile.risk_buffer_multiplier if long_bias else entry_high + zone_delta * profile.risk_buffer_multiplier
        if active_setup.startswith("Liquidity Sweep Reversal"):
            stop_loss = levels["Asian Low"] - zone_delta if long_bias else levels["Asian High"] + zone_delta
        elif active_setup == "VAL Retest Rejection":
            stop_loss = levels["VAL"] - zone_delta
        elif active_setup == "VAH Retest Rejection":
            stop_loss = levels["VAH"] + zone_delta
        elif active_setup.startswith("POC Pullback Continuation"):
            stop_loss = levels["VAL"] - zone_delta if long_bias else levels["VAH"] + zone_delta
        elif active_setup == "Bullish FVG Continuation":
            stop_loss = entry_low - zone_delta
        elif active_setup == "Bearish FVG Continuation":
            stop_loss = entry_high + zone_delta
        elif active_setup.startswith("VAH/VAL Break"):
            stop_loss = levels["VAL"] - zone_delta if long_bias else levels["VAH"] + zone_delta

        required_rr = self.setup_min_rr(setup_meta["family"])
        if profile.use_fixed_pip_geometry:
            entry_mid = (entry_low + entry_high) / 2.0
            pip = self._price_tick(self.symbol)
            if long_bias:
                stop_loss = entry_mid - profile.backtest_risk_pips * pip
                primary_target = entry_mid + profile.backtest_reward_pips * pip
            else:
                stop_loss = entry_mid + profile.backtest_risk_pips * pip
                primary_target = entry_mid - profile.backtest_reward_pips * pip
            target_label = "fixed_pip_geometry"
            rr_estimate = self.compute_rr((entry_low, entry_high), stop_loss, primary_target)
            target_meets_rr = rr_estimate is not None and rr_estimate >= required_rr
            target_note = f" Fixed pip geometry {profile.backtest_risk_pips}/{profile.backtest_reward_pips} applied."
        else:
            target_label, primary_target, rr_estimate, target_meets_rr, target_note = self.select_primary_target(
                active_setup=active_setup,
                direction=direction,
                levels=levels,
                entry_zone=(entry_low, entry_high),
                stop_loss=stop_loss,
                min_rr=required_rr,
            )
        if target_note:
            notes += f" {target_note}"
        if rr_estimate is not None and not target_meets_rr:
            recommended = False
            if grade == "A":
                grade = "B"
            elif grade == "B":
                grade = "C"
            notes += f" RR filter rejected setup ({rr_estimate:.2f} < {required_rr:.2f})."
        if session_allowed:
            notes += f" {session_note}"
        else:
            recommended = False
            if grade == "A":
                grade = "B"
            elif grade == "B":
                grade = "C"
            notes += f" {session_note}"
        if not self.setup_matches_focus(active_setup):
            recommended = False
            grade = "C"
            notes += f" Setup focus filter skipped non-matching setup: {active_setup}."
        if profile.preferred_setups and active_setup not in profile.preferred_setups:
            recommended = False
            if grade == "A":
                grade = "B"
            elif grade == "B":
                grade = "C"
            notes += " Setup is outside the preferred rotation from optimization."
        if profile.require_higher_tf_alignment and self.higher_timeframe_context and not self.higher_timeframe_context.get("aligned", False):
            recommended = False
        if profile.require_poc_proximity and not is_near(levels["POC"]):
            recommended = False
            grade = "C"
            notes += " POC proximity filter rejected the setup."

        return SetupSignal(
            bias=self.bias,
            setup_type=active_setup,
            grade=grade,
            recommended=recommended,
            notes=notes,
            entry_zone=(entry_low, entry_high),
            stop_loss=stop_loss,
            targets=targets,
            active_levels=levels,
            session_info={"current_session": self.current_session, "in_trading_window": self.in_trading_window, "price_position": self.price_position},
            price_position=self.price_position,
            liquidity_zones=self.liquidity_zones,
            analysis_context={
                "market_regime": self.market_regime,
                "higher_timeframe": self.higher_timeframe_context,
                "smc": self.smc_context,
                "multi_timeframe_confluence": self.higher_timeframe_context,
                "session_context": {
                    "current_session": self.current_session,
                    "in_trading_window": self.in_trading_window,
                    "allowed_sessions": self.setup_session_preferences(active_setup, setup_meta["family"]),
                    "session_allowed": session_allowed,
                    "session_note": session_note,
                },
                "setup_family": setup_meta["family"],
                "setup_tags": setup_meta["smc_tags"],
                "rr_estimate": round(rr_estimate, 4) if rr_estimate is not None else None,
                "min_rr_threshold": required_rr,
                "backtest_risk_pips": profile.backtest_risk_pips,
                "backtest_reward_pips": profile.backtest_reward_pips,
                "setup_focus": self.setup_focus or None,
                "momentum_state": self.momentum,
                "strategy_profile": profile.to_dict(),
                "trade_plan": {
                    "entry_price": round(float((entry_low + entry_high) / 2.0), 5),
                    "stop_loss": round(float(stop_loss), 5),
                    "primary_target": round(float(primary_target), 5),
                    "selected_target": round(float(primary_target), 5),
                    "selected_target_label": target_label,
                    "target_rr": round(float(rr_estimate), 2) if rr_estimate is not None else None,
                },
            },
        )

    def run(self) -> SetupSignal:
        self.connect()
        try:
            self.load_data()
            self.detect_sessions()
            self.calculate_volume_profile()
            self.determine_price_position()
            self.calculate_vwap()
            self.detect_structure()
            self.analyze_momentum()
            self.detect_market_regime()
            self.higher_timeframe_confirmation()
            self.detect_smc_concepts()
            signal = self.scan_setups()
            if self.model is not None:
                signal = self.apply_model(signal)
            else:
                signal.analysis_context.update({"model_mode": "rule-only"})
            symbol_tick = mt5.symbol_info_tick(self.symbol)
            symbol_info = mt5.symbol_info(self.symbol)
            spread = None
            if symbol_tick is not None:
                spread = round(float(symbol_tick.ask - symbol_tick.bid), 6)
            signal.analysis_context.update(
                {
                    "symbol": self.symbol,
                    "market_regime": self.market_regime,
                    "atr": round(self.atr, 6),
                    "range_expansion": round(self.range_expansion, 4),
                    "timeframe": self.timeframe,
                    "timeframe_label": self.timeframe_label_from_value(self.timeframe),
                    "higher_timeframe": self.higher_timeframe_context,
                    "smc": self.smc_context,
                    "spread": spread,
                    "symbol_visible": bool(symbol_info.visible) if symbol_info is not None else False,
                    "connection_status": "connected",
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            return signal
        finally:
            self.disconnect()

    @staticmethod
    def timeframe_model_path(model_dir: str, symbol: str, timeframe_label: str) -> str:
        os.makedirs(model_dir, exist_ok=True)
        return os.path.join(model_dir, f"{symbol.lower()}_{timeframe_label.lower()}_model.joblib")

    def retrain_recent_model(
        self,
        timeframe_label: str,
        model_dir: str,
        months: int = 4,
        cycles: int = 1,
        hours: Optional[List[int]] = None,
    ) -> Optional[str]:
        end = datetime.now(timezone.utc)
        start = self._shift_months(end, -months)
        self.load_data(date_from=start, date_to=end, bars=None)
        final_model_path = self.timeframe_model_path(model_dir, self.symbol, timeframe_label)
        candidate_model_path = f"{final_model_path}.candidate"
        results, reports = self.learn_from_backtest(
            model_path=candidate_model_path,
            cycles=cycles,
            hours=hours,
        )
        if not results:
            return None
        latest_score = reports[-1].validation_accuracy if reports else 0.0
        current_score = -1.0
        if os.path.exists(final_model_path):
            existing = TradingModel()
            existing.load(final_model_path)
            current_score = existing.validation_score
        if latest_score >= current_score:
            os.replace(candidate_model_path, final_model_path)
            candidate_meta = TradingModel._metadata_path(candidate_model_path)
            final_meta = TradingModel._metadata_path(final_model_path)
            if os.path.exists(candidate_meta):
                os.replace(candidate_meta, final_meta)
            return final_model_path
        for path in [candidate_model_path, TradingModel._metadata_path(candidate_model_path)]:
            if os.path.exists(path):
                os.remove(path)
        return final_model_path if os.path.exists(final_model_path) else None

    def log_live_signal(self, signal: SetupSignal, log_path: str) -> None:
        directory = os.path.dirname(log_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        primary_target = self.determine_primary_target(signal)
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "symbol": self.symbol,
            "grade": signal.grade,
            "recommended": signal.recommended,
            "setup_type": signal.setup_type,
            "bias": signal.bias,
            "entry_zone": list(signal.entry_zone),
            "entry_price": float(sum(signal.entry_zone) / 2.0),
            "stop_loss": signal.stop_loss,
            "targets": signal.targets,
            "primary_target": primary_target,
            "ml_score": signal.ml_score,
            "rr_estimate": signal.analysis_context.get("rr_estimate"),
            "analysis_context": signal.analysis_context,
            "notes": signal.notes,
            "outcome": None,
            "outcome_rr": None,
            "outcome_updated_at": None,
        }
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")

    @staticmethod
    def _signal_journal_entry(row: Dict[str, Any]) -> Dict[str, Any]:
        analysis_context = row.get("analysis_context", {}) if isinstance(row.get("analysis_context"), dict) else {}
        smc = analysis_context.get("smc", {}) if isinstance(analysis_context, dict) else {}
        return {
            "timestamp": row.get("outcome_updated_at") or datetime.now(timezone.utc).isoformat(),
            "signal_timestamp": row.get("timestamp"),
            "symbol": row.get("symbol"),
            "setup_type": row.get("setup_type"),
            "setup_family": analysis_context.get("setup_family", "unknown"),
            "setup_tags": analysis_context.get("setup_tags", []),
            "bias": row.get("bias"),
            "grade": row.get("grade"),
            "recommended": row.get("recommended"),
            "entry_price": row.get("entry_price"),
            "stop_loss": row.get("stop_loss"),
            "primary_target": row.get("primary_target"),
            "rr_estimate": row.get("rr_estimate"),
            "outcome": row.get("outcome"),
            "outcome_rr": row.get("outcome_rr"),
            "outcome_hit_level": row.get("outcome_hit_level"),
            "outcome_updated_at": row.get("outcome_updated_at"),
            "analysis_context": {
                "model_mode": analysis_context.get("model_mode"),
                "market_regime": analysis_context.get("market_regime"),
                "timeframe_label": analysis_context.get("timeframe_label"),
                "higher_timeframe": analysis_context.get("higher_timeframe"),
                "ml_confidence": analysis_context.get("ml_confidence"),
            },
            "smc_summary": {
                "bos": smc.get("bos", "none"),
                "choch": smc.get("choch", "none"),
                "premium_discount": smc.get("premium_discount", "n/a"),
                "liquidity_sweep": smc.get("liquidity_sweep", "none"),
                "order_block": smc.get("order_block"),
                "breaker_block": smc.get("breaker_block"),
                "fair_value_gap": smc.get("fair_value_gap"),
            },
            "notes": row.get("notes", ""),
        }

    @classmethod
    def append_outcome_journal(cls, row: Dict[str, Any], journal_path: str) -> None:
        directory = os.path.dirname(journal_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(journal_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(cls._signal_journal_entry(row)) + "\n")

    @staticmethod
    def live_log_summary(log_path: str, limit: int = 200) -> Dict[str, Any]:
        if not os.path.exists(log_path):
            return {
                "total_signals": 0,
                "grade_counts": {"A": 0, "B": 0, "C": 0},
                "setup_counts": {},
                "family_breakdown": {},
                "recommended_count": 0,
                "model_mode_counts": {},
                "outcome_counts": {},
                "recent": [],
            }
        rows: List[Dict[str, Any]] = []
        with open(log_path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                rows.append(json.loads(line))
        rows = rows[-limit:]
        grade_counts = {"A": 0, "B": 0, "C": 0}
        setup_counts: Dict[str, int] = {}
        family_breakdown: Dict[str, Dict[str, Any]] = {}
        model_mode_counts: Dict[str, int] = {}
        outcome_counts: Dict[str, int] = {}
        recommended_count = 0
        for row in rows:
            grade = row.get("grade", "C")
            if grade in grade_counts:
                grade_counts[grade] += 1
            setup = row.get("setup_type", "Unknown")
            setup_counts[setup] = setup_counts.get(setup, 0) + 1
            family = row.get("analysis_context", {}).get("setup_family", "unknown")
            family_bucket = family_breakdown.setdefault(
                family,
                {"total": 0, "wins": 0, "losses": 0, "pending": 0, "win_rate": 0.0, "share_of_setups": 0.0},
            )
            family_bucket["total"] += 1
            mode = row.get("analysis_context", {}).get("model_mode", "unknown")
            model_mode_counts[mode] = model_mode_counts.get(mode, 0) + 1
            outcome = row.get("outcome") or "pending"
            outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1
            if outcome == "win":
                family_bucket["wins"] += 1
            elif outcome == "loss":
                family_bucket["losses"] += 1
            else:
                family_bucket["pending"] += 1
            if row.get("recommended"):
                recommended_count += 1
        total_rows = len(rows)
        for bucket in family_breakdown.values():
            decided = bucket["wins"] + bucket["losses"]
            bucket["win_rate"] = (bucket["wins"] / decided * 100) if decided else 0.0
            bucket["share_of_setups"] = (bucket["total"] / total_rows * 100) if total_rows else 0.0
        return {
            "total_signals": len(rows),
            "grade_counts": grade_counts,
            "setup_counts": setup_counts,
            "family_breakdown": family_breakdown,
            "recommended_count": recommended_count,
            "model_mode_counts": model_mode_counts,
            "outcome_counts": outcome_counts,
            "recent": rows[-20:],
        }

    @classmethod
    def update_logged_signal_outcomes(cls, log_path: str, limit: int = 300, journal_path: Optional[str] = None) -> Dict[str, int]:
        if not os.path.exists(log_path):
            return {"updated": 0, "pending": 0}
        if journal_path is None:
            journal_path = os.path.join(os.path.dirname(log_path), "outcome_journal.jsonl")
        with open(log_path, "r", encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        updated = 0
        pending = 0
        for row in rows[-limit:]:
            if row.get("outcome") is not None:
                continue
            outcome = cls._resolve_logged_signal_outcome(row)
            if outcome is None:
                pending += 1
                continue
            row.update(outcome)
            cls.append_outcome_journal(row, journal_path)
            updated += 1
        with open(log_path, "w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
        return {"updated": updated, "pending": pending}

    @classmethod
    def export_live_log_csv(cls, log_path: str, csv_path: str) -> None:
        if not os.path.exists(log_path):
            return
        with open(log_path, "r", encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        if not rows:
            return
        frame = pd.DataFrame(rows)
        frame.to_csv(csv_path, index=False)

    @classmethod
    def export_outcome_journal_csv(cls, journal_path: str, csv_path: str) -> None:
        if not os.path.exists(journal_path):
            return
        with open(journal_path, "r", encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        if not rows:
            return
        frame = pd.DataFrame(rows)
        frame.to_csv(csv_path, index=False)

    @classmethod
    def _resolve_logged_signal_outcome(cls, row: Dict[str, Any], lookahead_bars: int = 12) -> Optional[Dict[str, Any]]:
        timeframe_label = row.get("analysis_context", {}).get("timeframe_label", "H1")
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        time_value = timeframe_map.get(timeframe_label, mt5.TIMEFRAME_H1)
        signal_time = datetime.fromisoformat(row["timestamp"])
        horizon = signal_time + timedelta(minutes=cls.timeframe_minutes(timeframe_label) * lookahead_bars)
        if not mt5.initialize():
            return None
        try:
            rates = mt5.copy_rates_range(row["symbol"], time_value, signal_time, horizon)
        finally:
            mt5.shutdown()
        if rates is None or len(rates) < 2:
            return None

        tick = 0.01 if row["symbol"].endswith("JPY") else 0.0001
        direction = 1 if row.get("bias") == "bullish" else -1
        entry_price = float(row.get("entry_price", sum(row["entry_zone"]) / 2.0))
        stop = float(row["stop_loss"])
        target = float(row.get("primary_target") or list(row["targets"].values())[0])
        future = pd.DataFrame(rates)
        future["time"] = pd.to_datetime(future["time"], unit="s", utc=True)
        future = future.iloc[1:]
        realized = None
        hit_level = None
        for _, bar in future.iterrows():
            high = float(bar["high"])
            low = float(bar["low"])
            if direction == 1:
                target_hit = high >= target
                stop_hit = low <= stop
            else:
                target_hit = low <= target
                stop_hit = high >= stop
            if target_hit and stop_hit:
                if abs(high - target) < abs(low - stop):
                    realized = True
                    hit_level = "target"
                else:
                    realized = False
                    hit_level = "stop"
                break
            if target_hit:
                realized = True
                hit_level = "target"
                break
            if stop_hit:
                realized = False
                hit_level = "stop"
                break
        if realized is None:
            return None
        risk = abs(entry_price - stop)
        rr = abs(target - entry_price) / risk if risk else None
        return {
            "outcome": "win" if realized else "loss",
            "outcome_rr": rr,
            "outcome_hit_level": hit_level,
            "outcome_updated_at": datetime.now(timezone.utc).isoformat(),
            "execution_tick": tick,
        }


def main() -> int:
    def parse_timeframe_list(value: str, timeframe_map: Dict[str, int]) -> List[Tuple[str, int]]:
        labels = [item.strip().upper() for item in value.split(",") if item.strip()]
        if not labels:
            raise RuntimeError("At least one timeframe is required")
        parsed: List[Tuple[str, int]] = []
        for label in labels:
            if label not in timeframe_map:
                raise RuntimeError(f"Unsupported timeframe: {label}")
            parsed.append((label, timeframe_map[label]))
        return parsed

    def print_backtest_results(results, title="Backtest Results"):
        count_a = sum(1 for result in results if result.signal.grade == "A")
        count_b = sum(1 for result in results if result.signal.grade == "B")
        count_c = sum(1 for result in results if result.signal.grade == "C")
        decided = [result for result in results if result.win is not None]
        recommended = [result for result in decided if result.signal.recommended]
        wins = sum(1 for result in decided if result.win)
        losses = sum(1 for result in decided if result.win is False)
        win_rate = (wins / len(decided) * 100) if decided else 0.0
        avg_rr = float(np.nanmean([result.rr for result in decided if result.rr is not None])) if decided else 0.0
        recommended_win_rate = (
            sum(1 for result in recommended if result.win) / len(recommended) * 100
            if recommended
            else 0.0
        )
        mistake_count = sum(
            1
            for result in decided
            if (result.signal.grade == "A" and result.win is False)
            or (result.signal.grade == "C" and result.win is True)
        )
        print(f"\n=== {title} ===")
        print(f"Total signals: {len(results)}")
        print(f"A-grade: {count_a} | B-grade: {count_b} | C-grade: {count_c}")
        print(f"Evaluated outcomes: {len(decided)} | Wins: {wins} | Losses: {losses} | Win rate: {win_rate:.1f}%")
        print(f"Recommended trades: {len(recommended)} | Recommended win rate: {recommended_win_rate:.1f}%")
        print(f"Average RR: {avg_rr:.2f} | Mistake count: {mistake_count}")
        print("\nRecent signals:")
        for result in results[-10:]:
            outcome = "W" if result.win else "L" if result.win is False else "?"
            rr_text = f"RR={result.rr:.2f}" if result.rr is not None else "RR=N/A"
            hit_text = f"hit={result.hit_level}" if result.hit_level else "hit=N/A"
            print(f"{result.time.isoformat()} | {result.signal.setup_type} | {result.signal.grade} | {outcome} | {rr_text} | {hit_text} | {result.signal.notes}")

    def print_walk_forward_reports(reports: List[WalkForwardWindowReport], symbol: str) -> None:
        grouped: Dict[str, List[WalkForwardWindowReport]] = {}
        for report in reports:
            grouped.setdefault(report.timeframe_label, []).append(report)

        for timeframe_label, items in grouped.items():
            print(f"\n=== Walk-Forward Summary: {symbol} {timeframe_label} ===")
            total_test_signals = sum(item.testing_signals for item in items)
            total_recommended = sum(item.recommended_signals for item in items)
            avg_validation = sum(item.validation_accuracy for item in items) / len(items)
            avg_overall = sum(item.overall_win_rate for item in items) / len(items)
            avg_recommended = sum(item.recommended_win_rate for item in items) / len(items)
            total_mistakes = sum(item.mistake_count for item in items)
            print(f"Windows: {len(items)} | Test signals: {total_test_signals} | Recommended: {total_recommended}")
            print(f"Average validation: {avg_validation:.3f} | Average win rate: {avg_overall:.1f}% | Average recommended win rate: {avg_recommended:.1f}%")
            print(f"Total mistake count: {total_mistakes}")
            print("\nWindow details:")
            for item in items:
                print(
                    f"{item.window_index}. "
                    f"train={item.train_start.date()}->{item.train_end.date()} | "
                    f"test={item.test_start.date()}->{item.test_end.date()} | "
                    f"train signals={item.training_signals} | "
                    f"test signals={item.testing_signals} | "
                    f"validation={item.validation_accuracy:.3f} | "
                    f"recommended win rate={item.recommended_win_rate:.1f}% | "
                    f"mistakes={item.mistake_count}"
                )
                if item.note:
                    print(f"   note: {item.note}")

    parser = argparse.ArgumentParser(description="MT5 Forex Smart Money Analyzer")
    parser.add_argument("symbol", type=str, help="Symbol to analyze, e.g. EURUSD")
    parser.add_argument("timeframe", type=str, nargs="?", default="H1", help="Timeframe such as H1, H4, M30")
    parser.add_argument("--bars", type=int, default=300, help="Number of bars to load")
    parser.add_argument("--min-rr", type=float, default=1.2, help="Minimum reward-to-risk ratio required for a setup")
    parser.add_argument("--setup-focus", type=str, default="", help="Optional setup name filter such as 'VAH/VAL Break' or 'POC'")
    parser.add_argument("--backtest", action="store_true", help="Run a historical scan of early London session setups")
    parser.add_argument("--backtest-days", type=int, default=30, help="Historical days to load for backtests")
    parser.add_argument("--adaptive-monthly", action="store_true", help="Run month-by-month adaptive optimization")
    parser.add_argument("--adaptive-history-months", type=int, default=12, help="Months of history for monthly adaptive optimization")
    parser.add_argument("--adaptive-train-months", type=int, default=1, help="Training months per adaptive window")
    parser.add_argument("--adaptive-test-months", type=int, default=1, help="Testing months per adaptive window")
    parser.add_argument("--retrain-after-backtest", action="store_true", help="After backtest, automatically train ML model and regrade with updated model")
    parser.add_argument("--learn-cycles", type=int, default=1, help="Number of learn/backtest cycles to run when retraining")
    parser.add_argument("--optimize-strategy", action="store_true", help="Iteratively tweak strategy filters until target win rate and RR are reached or max cycles are used")
    parser.add_argument("--target-win-rate", type=float, default=55.0, help="Target recommended win rate for strategy optimization")
    parser.add_argument("--target-rr", type=float, default=1.8, help="Target average RR for strategy optimization")
    parser.add_argument("--fixed-pip-geometry", action="store_true", help="Use fixed 25/50 pip geometry for backtests")
    parser.add_argument("--train-model", action="store_true", help="Train an ML model from backtest outcome data")
    parser.add_argument("--walk-forward", action="store_true", help="Run rolling train/test backtests across a long date range")
    parser.add_argument("--walk-forward-timeframes", type=str, default="M5,M15,M30,H1", help="Comma-separated timeframes for walk-forward runs")
    parser.add_argument("--train-months", type=int, default=2, help="Months in each walk-forward training window")
    parser.add_argument("--test-months", type=int, default=2, help="Months in each walk-forward testing window")
    parser.add_argument("--history-months", type=int, default=24, help="Total months of history for walk-forward runs")
    parser.add_argument("--model-path", type=str, default="forex_analyzer_model.joblib", help="Path to save or load the ML model")
    parser.add_argument("--predict-model", type=str, default="", help="Load a trained model and apply ML grading to live signals")
    parser.add_argument("--notify-b", action="store_true", help="Send alerts for B-grade setups as well as A-grade")
    parser.add_argument("--alert-log", type=str, default="", help="Optional path to append alert messages")
    parser.add_argument("--mt5-notify", action="store_true", help="Send alert as an MT5 notification")
    parser.add_argument("--mt5-mail", action="store_true", help="Send alert as MT5 email when configured")
    parser.add_argument("--news-json", type=str, default="", help="Optional JSON file of economic news events to avoid during backtests and live analysis")
    args = parser.parse_args()

    timeframe_map = {
        "M1": mt5.TIMEFRAME_M1,
        "M5": mt5.TIMEFRAME_M5,
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4,
        "D1": mt5.TIMEFRAME_D1,
    }
    timeframe = timeframe_map.get(args.timeframe.upper(), mt5.TIMEFRAME_H1)
    strategy_profile = StrategyProfile(
        entry_timeframes=["M5", "M15"],
        london_entry_hours=[7, 8, 9],
        min_rr=args.min_rr,
        target_win_rate=args.target_win_rate,
        target_avg_rr=args.target_rr,
        use_fixed_pip_geometry=args.fixed_pip_geometry,
    )
    analyzer = ForexMT5Analyzer(
        symbol=args.symbol,
        timeframe=timeframe,
        bars=args.bars,
        min_rr=args.min_rr,
        setup_focus=args.setup_focus,
        strategy_profile=strategy_profile,
    )
    if args.news_json:
        analyzer.load_news_events(args.news_json)

    if args.walk_forward:
        try:
            timeframe_specs = parse_timeframe_list(args.walk_forward_timeframes, timeframe_map)
            analyzer.connect()
            all_reports: List[WalkForwardWindowReport] = []
            for timeframe_label, timeframe_value in timeframe_specs:
                tf_analyzer = ForexMT5Analyzer(symbol=args.symbol, timeframe=timeframe_value, bars=args.bars)
                reports = tf_analyzer.walk_forward_backtest(
                    timeframe_label=timeframe_label,
                    model_path=args.model_path,
                    learn_cycles=args.learn_cycles,
                    train_months=args.train_months,
                    test_months=args.test_months,
                    total_months=args.history_months,
                )
                all_reports.extend(reports)
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1
        finally:
            analyzer.disconnect()

        print_walk_forward_reports(all_reports, args.symbol.upper())
        return 0

    if args.predict_model:
        try:
            analyzer.load_ml_model(args.predict_model)
            print(f"Loaded ML model: {args.predict_model}")
        except Exception as exc:
            print(f"[ERROR] Unable to load model: {exc}")
            return 1

    if args.train_model:
        try:
            analyzer.connect()
            analyzer.load_data()
            results = analyzer.backtest()
            score = analyzer.train_model(results, args.model_path)
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1
        finally:
            analyzer.disconnect()
        print("\n=== ML Model Training Complete ===")
        print(f"Model saved to: {args.model_path}")
        print(f"Validation accuracy: {score:.3f}")
        return 0

    if args.backtest:
        try:
            analyzer.connect()
            backtest_end = datetime.now(timezone.utc)
            backtest_start = backtest_end - timedelta(days=args.backtest_days)
            analyzer.load_data(date_from=backtest_start, date_to=backtest_end, bars=None)
            results = analyzer.backtest()
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1
        else:
            print(f"\nSymbol: {args.symbol.upper()} | Timeframe: {args.timeframe.upper()}")
            print_backtest_results(results, "Forex MT5 Analyzer Backtest (Rule-based Grades)")
            family_summary_path = os.path.join(
                os.path.dirname(__file__),
                "data",
                f"{args.symbol.upper()}_{args.timeframe.upper()}_family_summary.csv",
            )
            analyzer.export_backtest_family_summary_csv(family_summary_path, results)
            print(f"Family summary CSV: {family_summary_path}")

            if args.retrain_after_backtest:
                try:
                    updated_results, reports = analyzer.learn_from_backtest(
                        model_path=args.model_path,
                        cycles=args.learn_cycles,
                    )
                    for report in reports:
                        print(
                            f"Cycle {report.cycle}: "
                            f"validation={report.validation_accuracy:.3f} | "
                            f"signals={report.total_signals} | "
                            f"recommended={report.recommended_signals} | "
                            f"recommended win rate={report.recommended_win_rate:.1f}% | "
                            f"mistakes={report.mistake_count}"
                        )
                    print_backtest_results(updated_results, "Forex MT5 Analyzer Backtest (Iterative ML Grades)")
                    if reports:
                        print(f"\nLatest validation accuracy: {reports[-1].validation_accuracy:.3f}")
                except Exception as exc:
                    print(f"[ERROR] Failed to retrain and regrade: {exc}")
        finally:
            analyzer.disconnect()
        return 0

    if args.adaptive_monthly:
        try:
            analyzer.connect()
            reports = analyzer.adaptive_monthly_optimization(
                model_path=args.model_path,
                history_months=args.adaptive_history_months,
                train_months=args.adaptive_train_months,
                test_months=args.adaptive_test_months,
                learn_cycles=args.learn_cycles,
            )
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1
        finally:
            analyzer.disconnect()
        print("\n=== Monthly Adaptive Optimization ===")
        for report in reports:
            print(
                f"Month {report.month_index}: "
                f"train={report.train_start.date()}->{report.train_end.date()} | "
                f"test={report.test_start.date()}->{report.test_end.date()} | "
                f"recommended win rate={report.recommended_win_rate:.1f}% | "
                f"avg RR={report.avg_rr:.2f} | "
                f"accepted={'Yes' if report.accepted else 'No'}"
            )
            if report.adjustments:
                print(f"   adjustments: {'; '.join(report.adjustments)}")
            if report.note:
                print(f"   note: {report.note}")
        adaptive_csv = os.path.join(os.path.dirname(__file__), "data", f"{args.symbol.upper()}_{args.timeframe.upper()}_adaptive_monthly.csv")
        analyzer.export_adaptive_monthly_csv(adaptive_csv, reports)
        print(f"Monthly adaptive CSV: {adaptive_csv}")
        return 0

    if args.optimize_strategy:
        try:
            analyzer.connect()
            analyzer.load_data()
            report = analyzer.optimize_strategy(
                model_path=args.model_path,
                cycles=args.learn_cycles,
            )
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1
        finally:
            analyzer.disconnect()

        print("\n=== Strategy Optimization Report ===")
        print(
            f"Symbol: {report.symbol} | Timeframe: {report.timeframe_label} | "
            f"Target Win Rate: {report.target_win_rate:.1f}% | Target RR: {report.target_avg_rr:.2f}"
        )
        print(
            f"Accepted: {'Yes' if report.accepted else 'No'} | "
            f"Best Cycle: {report.best_cycle} | "
            f"Best Recommended Win Rate: {report.best_win_rate:.1f}% | "
            f"Best Avg RR: {report.best_avg_rr:.2f}"
        )
        for item in report.cycles:
            print(
                f"Cycle {item.cycle}: win rate={item.win_rate:.1f}% | "
                f"recommended win rate={item.recommended_win_rate:.1f}% | "
                f"avg RR={item.avg_rr:.2f} | "
                f"recommended trades={item.recommended_count}/{item.total_signals}"
            )
            if item.adjustments:
                print(f"  Adjustments: {' '.join(item.adjustments)}")
        print(f"Best profile: {json.dumps(report.best_profile, indent=2)}")
        return 0

    try:
        signal = analyzer.run()
    except Exception as exc:
        print(f"[ERROR] {exc}")
        return 1

    print("\n=== Forex MT5 Smart Money Analyzer ===")
    print(f"Symbol: {args.symbol.upper()} | Timeframe: {args.timeframe.upper()}")
    print(f"Bias: {signal.bias}")
    print(f"Active setup: {signal.setup_type}")
    print(f"Grade: {signal.grade} | Recommended: {'Yes' if signal.recommended else 'No'}")
    print(f"Entry Zone: {signal.entry_zone[0]:.5f} - {signal.entry_zone[1]:.5f}")
    print(f"Stop Loss: {signal.stop_loss:.5f}")
    print("Targets:")
    for label, value in signal.targets.items():
        print(f"  - {label}: {value:.5f}")
    print("Key levels:")
    for label, value in signal.active_levels.items():
        print(f"  - {label}: {value:.5f}")
    print(f"Session: {signal.session_info.get('current_session', 'unknown')} | Trading window: {signal.session_info.get('in_trading_window', False)}")
    print(f"Value position: {signal.price_position}")
    if signal.analysis_context.get("rr_estimate") is not None:
        print(f"Estimated RR: {signal.analysis_context['rr_estimate']:.2f} | Min RR: {signal.analysis_context.get('min_rr_threshold', 0):.2f}")
    smc = signal.analysis_context.get("smc", {})
    if smc:
        print(
            "SMC: "
            f"BOS={smc.get('bos', 'none')} | "
            f"CHoCH={smc.get('choch', 'none')} | "
            f"Premium/Discount={smc.get('premium_discount', 'n/a')} | "
            f"Sweep={smc.get('liquidity_sweep', 'none')}"
        )
    print("Top liquidity zones:")
    for zone in signal.liquidity_zones[:4]:
        print(f"  - {zone['name']} ({zone['type']}): {zone['price']:.5f}")
    if signal.ml_score is not None:
        print(f"ML score: {signal.ml_score:.2f}")
    print(f"Notes: {signal.notes}")

    notifier = AlertManager(
        notify_b_grade=args.notify_b,
        log_path=args.alert_log or None,
        send_mt5_notification=args.mt5_notify,
        send_mt5_mail=args.mt5_mail,
    )
    notifier.send(args.symbol.upper(), args.timeframe.upper(), signal)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
