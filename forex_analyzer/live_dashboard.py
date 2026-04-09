#!/usr/bin/env python3
"""Live CLI dashboard for MT5 forex analysis."""
from __future__ import annotations

import argparse
import os
import time
from typing import Optional

import MetaTrader5 as mt5
from forex_analyzer.mt5_analyzer import ForexMT5Analyzer, SetupSignal


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def render_dashboard(symbol: str, timeframe: str, signal: SetupSignal, interval: int, run_count: int) -> None:
    header = f"Forex MT5 Live Dashboard | {symbol} | {timeframe} | Refresh every {interval}s"
    print(header)
    print("=" * len(header))
    print(f"Bias: {signal.bias}")
    print(f"Structure: {signal.setup_type if signal.setup_type != 'None' else 'No active setup'}")
    print(f"Grade: {signal.grade} | Recommended: {'Yes' if signal.recommended else 'No'}")
    print(f"Entry Zone: {signal.entry_zone[0]:.5f} - {signal.entry_zone[1]:.5f}")
    print(f"Stop Loss: {signal.stop_loss:.5f}")
    print("Targets:")
    for label, value in signal.targets.items():
        print(f"  {label.ljust(12)} : {value:.5f}")
    print("Key levels:")
    for label, value in signal.active_levels.items():
        print(f"  {label.ljust(12)} : {value:.5f}")
    print("Notes:")
    print(f"  {signal.notes}")
    print("-")
    print(f"Run #: {run_count}")
    print("Press Ctrl+C to quit.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Live MT5 Forex Smart Money Dashboard")
    parser.add_argument("symbol", type=str, help="Symbol to analyze, e.g. EURUSD")
    parser.add_argument("timeframe", type=str, nargs="?", default="H1", help="Timeframe level such as H1, H4, M30")
    parser.add_argument("--bars", type=int, default=300, help="Number of bars to load per refresh")
    parser.add_argument("--interval", type=int, default=30, help="Refresh interval in seconds")
    parser.add_argument("--max-refresh", type=int, default=0, help="Maximum refresh cycles; 0 means run forever")
    parser.add_argument("--notify-b", action="store_true", help="Enable B-grade alert notifications")
    parser.add_argument("--alert-log", type=str, default="", help="Optional alert log file path")
    parser.add_argument("--mt5-notify", action="store_true", help="Send MT5 push notifications for alerts")
    parser.add_argument("--mt5-mail", action="store_true", help="Send MT5 mail for alerts when configured")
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
    timeframe_key = args.timeframe.upper()
    timeframe_value = timeframe_map.get(timeframe_key, mt5.TIMEFRAME_H1)

    analyzer = ForexMT5Analyzer(symbol=args.symbol, timeframe=timeframe_value, bars=args.bars)

    run_count = 0
    try:
        while True:
            run_count += 1
            try:
                signal = analyzer.run()
            except Exception as exc:
                clear_screen()
                print(f"[ERROR] {exc}")
                if args.max_refresh and run_count >= args.max_refresh:
                    return 1
                time.sleep(args.interval)
                continue

            clear_screen()
            render_dashboard(args.symbol.upper(), timeframe_key, signal, args.interval, run_count)

            if signal.grade == "A" or (signal.grade == "B" and args.notify_b):
                from forex_analyzer.mt5_analyzer import AlertManager

                notifier = AlertManager(
                    notify_b_grade=args.notify_b,
                    log_path=args.alert_log or None,
                    send_mt5_notification=args.mt5_notify,
                    send_mt5_mail=args.mt5_mail,
                )
                notifier.send(args.symbol.upper(), timeframe_key, signal)

            if args.max_refresh and run_count >= args.max_refresh:
                break

            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nDashboard stopped by user.")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
