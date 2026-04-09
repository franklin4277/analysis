#!/usr/bin/env python3
"""Forex MT5 Analyzer using Smart Money Concepts, Volume Profile, VWAP, and session timing."""
from __future__ import annotations

import argparse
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


@dataclass
class BacktestResult:
    time: datetime
    signal: SetupSignal
    win: Optional[bool]
    rr: Optional[float]
    hit_level: Optional[str] = None
    hit_level: Optional[str]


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
    def __init__(self, symbol: str, timeframe=mt5.TIMEFRAME_H1, bars: int = 300):
        self.symbol = symbol.upper()
        self.timeframe = timeframe
        self.bars = bars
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

    @staticmethod
    def _price_tick(symbol: str) -> float:
        return 0.01 if symbol.endswith("JPY") else 0.0001

    @staticmethod
    def _round_price(price: float, tick: float) -> float:
        return round(round(price / tick) * tick, 5)

    @staticmethod
    def _session_name(dt: datetime) -> Optional[str]:
        hour = dt.hour
        if hour >= 22 or hour < 7:
            return "Asian"
        if 7 <= hour < 16:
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

    def load_data(self) -> None:
        utc_to = datetime.now(timezone.utc)
        utc_from = utc_to - timedelta(days=14)
        rates = mt5.copy_rates_range(self.symbol, self.timeframe, utc_from, utc_to)
        if rates is None or len(rates) == 0:
            raise RuntimeError(f"Unable to load history for {self.symbol}")
        self.df = pd.DataFrame(rates)
        self.df["time"] = pd.to_datetime(self.df["time"], unit="s", utc=True)
        self.df = self.df.tail(self.bars).reset_index(drop=True)
        self.df["typical"] = (self.df["open"] + self.df["high"] + self.df["low"] + self.df["close"] ) / 4.0
        self.df["body"] = abs(self.df["close"] - self.df["open"])
        self.df["range"] = self.df["high"] - self.df["low"]
        self.df["upper_wick"] = self.df["high"] - self.df[[("open", "close")]].max(axis=1)
        self.df["lower_wick"] = self.df[[("open", "close")]].min(axis=1) - self.df["low"]
        self.df["session"] = self.df["time"].apply(self._session_name)
        self.df["session_date"] = self.df["time"].apply(self._assign_session_date)

    def detect_sessions(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        current = self.df.iloc[-1]
        self.current_time = current["time"]
        self.current_session = self._session_name(self.current_time) or "unknown"
        self.in_trading_window = (
            self.current_session == "London" and 7 <= self.current_time.hour < 10
        )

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
            (recent.loc[i, "close"] < recent.loc[i, "open"] and direction == "bullish") or
            (recent.loc[i, "close"] > recent.loc[i, "open"] and direction == "bearish")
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
        near_vah = 1 if abs(close - levels["VAH"]) <= zone_delta * 1.5 else 0
        near_val = 1 if abs(close - levels["VAL"]) <= zone_delta * 1.5 else 0
        near_poc = 1 if abs(close - levels["POC"]) <= zone_delta * 1.5 else 0
        top_liquidity = self.liquidity_zones[0]["priority"] if self.liquidity_zones else 5
        return [direction, structure, momentum, pos, int(self.in_trading_window), near_vah, near_val, near_poc, target_dist, len(self.liquidity_zones), top_liquidity]

    def build_targets(self, active_setup: str, direction: str, levels: Dict[str, float]) -> Dict[str, float]:
        if active_setup.startswith("Liquidity Sweep Reversal"):
            if direction == "bullish":
                return {"First Target": levels["POC"], "Second Target": levels["VAH"], "Third Target": levels["Asian High"]}
            return {"First Target": levels["POC"], "Second Target": levels["VAL"], "Third Target": levels["Asian Low"]}
        if active_setup.startswith("POC Pullback Continuation"):
            if direction == "bullish":
                return {"First Target": levels["VAH"], "Second Target": levels["Asian High"], "Third Target": levels["POC"]}
            return {"First Target": levels["VAL"], "Second Target": levels["Asian Low"], "Third Target": levels["POC"]}
        if active_setup.startswith("VAH/VAL Break"):
            if direction == "bullish":
                return {"First Target": levels["Asian High"], "Second Target": levels["POC"], "Third Target": levels["VAH"]}
            return {"First Target": levels["Asian Low"], "Second Target": levels["POC"], "Third Target": levels["VAL"]}
        return {"POC": levels["POC"], "VAH": levels["VAH"], "VAL": levels["VAL"], "Asian High": levels["Asian High"], "Asian Low": levels["Asian Low"]}

    def determine_primary_target(self, signal: SetupSignal) -> float:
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
        entry_price = float(self.df.loc[index, "close"])
        stop = signal.stop_loss
        target = self.determine_primary_target(signal)
        direction = 1 if signal.bias == "bullish" else -1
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

    def analyze_at_index(self, index: int) -> SetupSignal:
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
        return temp.scan_setups()

    def build_training_dataset(self, results: List[BacktestResult]) -> Tuple[np.ndarray, np.ndarray]:
        X: List[List[float]] = []
        y: List[int] = []
        for result in results:
            if result.win is None:
                continue
            features = self.signal_features(result.signal)
            X.append(features)
            y.append(1 if result.win else 0)
        return np.array(X), np.array(y)

    def train_model(self, results: List[BacktestResult], model_path: str, test_size: float = 0.2) -> float:
        X, y = self.build_training_dataset(results)
        if len(X) == 0:
            raise RuntimeError("No eligible training examples")
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=42, stratify=y)
        classifier = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42)
        classifier.fit(X_train, y_train)
        self.model = TradingModel(classifier=classifier, model_path=model_path)
        self.model.save(model_path)
        return float(classifier.score(X_test, y_test))

    def load_ml_model(self, model_path: str) -> None:
        model = TradingModel()
        model.load(model_path)
        self.model = model

    def apply_model(self, signal: SetupSignal) -> SetupSignal:
        if self.model is None or self.model.classifier is None:
            return signal
        features = self.signal_features(signal)
        probability = self.model.predict_proba(features)
        if probability is None:
            return signal
        ml_grade = self.model.grade_from_probability(probability)
        signal.ml_score = probability
        signal.notes += f" ML grade={ml_grade} prob={probability:.2f}."
        signal.grade = ml_grade
        signal.recommended = ml_grade in ["A", "B"]
        return signal

    def backtest(self, hours: Optional[List[int]] = None) -> List[BacktestResult]:
        if self.df is None:
            raise RuntimeError("Data not loaded")
        if hours is None:
            hours = [7, 8, 9]
        results: List[BacktestResult] = []
        for i, row in self.df.iterrows():
            if row["session"] != "London" or row["time"].hour not in hours:
                continue
            if i < 60:
                continue
            signal = self.analyze_at_index(i)
            if signal.setup_type != "None":
                win, rr, hit_level = self.evaluate_signal(signal, i)
                results.append(BacktestResult(time=row["time"], signal=signal, win=win, rr=rr, hit_level=hit_level))
        return results

    def scan_setups(self) -> SetupSignal:
        if self.df is None or self.profile is None:
            raise RuntimeError("Analysis inputs not ready")
        close = float(self.df["close"].iloc[-1])
        long_bias = self.bias == "bullish"
        levels = {
            "Asian High": self.session_markers["Asian High"],
            "Asian Low": self.session_markers["Asian Low"],
            "VAH": self.profile.vah,
            "VAL": self.profile.val,
            "POC": self.profile.poc,
        }
        zone_delta = self._price_tick(self.symbol) * 6
        entry_low = close - zone_delta
        entry_high = close + zone_delta
        active_setup = "No trade"
        grade = "C"
        recommended = False
        notes = "Conditions do not meet strict setup requirements."
        targets: Dict[str, float] = {}

        def is_near(level):
            return abs(close - level) <= zone_delta * 1.5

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
            )

        lr_vah = self.acceptance_rejection(levels["VAH"], "bullish")
        lr_val = self.acceptance_rejection(levels["VAL"], "bearish")
        poc_reg = self.poc_behavior()

        sweep_reversal = False
        if close > levels["Asian High"] and lr_vah["rejection"] and close < levels["VAH"] + zone_delta:
            sweep_reversal = True
            active_setup = "Liquidity Sweep Reversal"
            entry_low = levels["Asian High"]
            entry_high = min(close, levels["VAH"])
            notes = "Asian high swept then rejected near value area high."
        elif close < levels["Asian Low"] and lr_val["rejection"] and close > levels["VAL"] - zone_delta:
            sweep_reversal = True
            active_setup = "Liquidity Sweep Reversal"
            entry_low = max(close, levels["VAL"])
            entry_high = levels["Asian Low"]
            notes = "Asian low swept then rejected near value area low."

        poc_pullback = False
        if self.structure in ["bullish", "bearish"] and self.bias != "neutral" and is_near(levels["POC"]):
            direction = "bullish" if long_bias else "bearish"
            poc_accept = self.acceptance_rejection(levels["POC"], direction)
            if poc_accept["acceptance"] and self.momentum == "strong":
                poc_pullback = True
                active_setup = "POC Pullback Continuation"
                entry_low = levels["POC"] - zone_delta if long_bias else levels["POC"] - zone_delta * 0.5
                entry_high = levels["POC"] + zone_delta if not long_bias else levels["POC"] + zone_delta * 0.5
                notes = "Strong trend bias with POC retest and reaction."

        vah_val_break = False
        if close > levels["VAH"] or close < levels["VAL"]:
            direction = "bullish" if close > levels["VAH"] else "bearish"
            level = levels["VAH"] if direction == "bullish" else levels["VAL"]
            lr = self.acceptance_rejection(level, direction)
            if lr["acceptance"]:
                vah_val_break = True
                active_setup = "VAH/VAL Break (Continuation)"
                entry_low = level if direction == "bullish" else close
                entry_high = close if direction == "bullish" else level
                notes = "Value area break accepted in the direction of bias."
            elif lr["rejection"]:
                vah_val_break = True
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
            )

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
        if any(abs(close - zone["price"]) <= zone_delta * 1.5 for zone in self.liquidity_zones[:3]):
            confluences += 1
        if (self.price_position == "above value" and long_bias) or (self.price_position == "below value" and not long_bias):
            confluences += 1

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

        stop_loss = entry_low - zone_delta * 1.5 if long_bias else entry_high + zone_delta * 1.5
        if active_setup.startswith("Liquidity Sweep Reversal"):
            stop_loss = levels["Asian Low"] - zone_delta if long_bias else levels["Asian High"] + zone_delta
        elif active_setup.startswith("POC Pullback Continuation"):
            stop_loss = levels["VAL"] - zone_delta if long_bias else levels["VAH"] + zone_delta
        elif active_setup.startswith("VAH/VAL Break"):
            stop_loss = levels["VAL"] - zone_delta if long_bias else levels["VAH"] + zone_delta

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
            signal = self.scan_setups()
            if self.model is not None:
                signal = self.apply_model(signal)
            return signal
        finally:
            self.disconnect()


def main() -> int:
    parser = argparse.ArgumentParser(description="MT5 Forex Smart Money Analyzer")
    parser.add_argument("symbol", type=str, help="Symbol to analyze, e.g. EURUSD")
    parser.add_argument("timeframe", type=str, nargs="?", default="H1", help="Timeframe such as H1, H4, M30")
    parser.add_argument("--bars", type=int, default=300, help="Number of bars to load")
    parser.add_argument("--backtest", action="store_true", help="Run a historical scan of early London session setups")
    parser.add_argument("--retrain-after-backtest", action="store_true", help="After backtest, automatically train ML model and regrade with updated model")
    parser.add_argument("--train-model", action="store_true", help="Train an ML model from backtest outcome data")
    parser.add_argument("--model-path", type=str, default="forex_analyzer_model.joblib", help="Path to save or load the ML model")
    parser.add_argument("--predict-model", type=str, default="", help="Load a trained model and apply ML grading to live signals")
    parser.add_argument("--notify-b", action="store_true", help="Send alerts for B-grade setups as well as A-grade")
    parser.add_argument("--alert-log", type=str, default="", help="Optional path to append alert messages")
    parser.add_argument("--mt5-notify", action="store_true", help="Send alert as an MT5 notification")
    parser.add_argument("--mt5-mail", action="store_true", help="Send alert as MT5 email when configured")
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
    analyzer = ForexMT5Analyzer(symbol=args.symbol, timeframe=timeframe, bars=args.bars)
    if args.predict_model:
        try:
            analyzer.load_ml_model(args.predict_model)
            print(f"Loaded ML model: {args.predict_model}")
        except Exception as exc:
            print(f"[ERROR] Unable to load model: {exc}")
            return 1

    if args.train_model:
        try:
            analyzer.load_data()
            results = analyzer.backtest()
            score = analyzer.train_model(results, args.model_path)
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1
        print("\n=== ML Model Training Complete ===")
        print(f"Model saved to: {args.model_path}")
        print(f"Validation accuracy: {score:.3f}")
        return 0

    if args.backtest:
        try:
            analyzer.load_data()
            results = analyzer.backtest()
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return 1

        def print_backtest_results(results, title="Backtest Results"):
            count_a = sum(1 for result in results if result.signal.grade == "A")
            count_b = sum(1 for result in results if result.signal.grade == "B")
            count_c = sum(1 for result in results if result.signal.grade == "C")
            decided = [result for result in results if result.win is not None]
            wins = sum(1 for result in decided if result.win)
            losses = sum(1 for result in decided if result.win is False)
            win_rate = (wins / len(decided) * 100) if decided else 0.0
            avg_rr = float(np.nanmean([result.rr for result in decided if result.rr is not None])) if decided else 0.0
            print(f"\n=== {title} ===")
            print(f"Symbol: {args.symbol.upper()} | Timeframe: {args.timeframe.upper()}")
            print(f"Total signals: {len(results)}")
            print(f"A-grade: {count_a} | B-grade: {count_b} | C-grade: {count_c}")
            print(f"Evaluated outcomes: {len(decided)} | Wins: {wins} | Losses: {losses} | Win rate: {win_rate:.1f}%")
            print(f"Average RR: {avg_rr:.2f}")
            print("\nRecent signals:")
            for result in results[-10:]:
                outcome = "W" if result.win else "L" if result.win is False else "?"
                rr_text = f"RR={result.rr:.2f}" if result.rr is not None else "RR=N/A"
                hit_text = f"hit={result.hit_level}" if result.hit_level else "hit=N/A"
                print(f"{result.time.isoformat()} | {result.signal.setup_type} | {result.signal.grade} | {outcome} | {rr_text} | {hit_text} | {result.signal.notes}")

        print_backtest_results(results, "Forex MT5 Analyzer Backtest (Rule-based Grades)")

        if args.retrain_after_backtest:
            try:
                score = analyzer.train_model(results, args.model_path)
                analyzer.load_ml_model(args.model_path)
                updated_results = analyzer.backtest()
                print_backtest_results(updated_results, "Forex MT5 Analyzer Backtest (ML-enhanced Grades)")
                print(f"\nML Model trained and applied. Validation accuracy: {score:.3f}")
            except Exception as exc:
                print(f"[ERROR] Failed to retrain and regrade: {exc}")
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
