#!/usr/bin/env python3
"""Live CLI dashboard for MT5 forex analysis."""
from __future__ import annotations

import argparse
import os
import sys
import time
from typing import Optional

import MetaTrader5 as mt5

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from forex_analyzer.mt5_analyzer import ForexMT5Analyzer, SetupSignal
from forex_analyzer.config import DATA_DIR, MODEL_DIR


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def render_dashboard(symbol: str, timeframe: str, signal: SetupSignal, interval: int, run_count: int) -> None:
    header = f"Forex MT5 Live Dashboard | {symbol} | {timeframe} | Refresh every {interval}s"
    print(header)
    print("=" * len(header))
    print(f"Bias: {signal.bias}")
    print(f"Structure: {signal.setup_type if signal.setup_type != 'None' else 'No active setup'}")
    print(f"Grade: {signal.grade} | Recommended: {'Yes' if signal.recommended else 'No'}")
    print(f"Model Mode: {signal.analysis_context.get('model_mode', 'rule-only')}")
    print(f"Market Regime: {signal.analysis_context.get('market_regime', 'unknown')}")
    session_context = signal.analysis_context.get("session_context", {})
    if session_context:
        print(f"Session Rule: {session_context.get('session_note', '-')}")
        print(f"Allowed Sessions: {', '.join(session_context.get('allowed_sessions', [])) or '-'}")
    mtf = signal.analysis_context.get("multi_timeframe_confluence") or signal.analysis_context.get("higher_timeframe", {})
    if mtf:
        chain = mtf.get("chain", [])
        chain_text = " > ".join(f"{item.get('timeframe', '?')}:{item.get('bias', 'unknown')}" for item in chain) if chain else "-"
        achieved = len(chain)
        required = mtf.get("required_depth", achieved)
        print(f"MTF Confluence: {mtf.get('confluence_score', 0.0):.2f} | {achieved}/{required} | {chain_text}")
    if signal.ml_score is not None:
        print(f"ML Probability: {signal.ml_score:.2f} | Confidence: {signal.analysis_context.get('ml_confidence', 0):.2f}")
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
    parser.add_argument("--min-rr", type=float, default=1.2, help="Minimum reward-to-risk ratio required for a setup")
    parser.add_argument("--setup-focus", type=str, default="", help="Optional setup filter such as 'POC' or 'VAH/VAL Break'")
    parser.add_argument("--interval", type=int, default=30, help="Refresh interval in seconds")
    parser.add_argument("--max-refresh", type=int, default=0, help="Maximum refresh cycles; 0 means run forever")
    parser.add_argument("--notify-b", action="store_true", help="Enable B-grade alert notifications")
    parser.add_argument("--alert-log", type=str, default="", help="Optional alert log file path")
    parser.add_argument("--mt5-notify", action="store_true", help="Send MT5 push notifications for alerts")
    parser.add_argument("--mt5-mail", action="store_true", help="Send MT5 mail for alerts when configured")
    parser.add_argument("--retrain-months", type=int, default=4, help="Months of recent data for live retraining")
    parser.add_argument("--retrain-cycles", type=int, default=1, help="Learning cycles for live retraining")
    parser.add_argument("--retrain-every", type=int, default=0, help="Retrain every N refresh cycles; 0 disables")
    parser.add_argument("--signal-log", type=str, default=str(DATA_DIR / "live_signals.jsonl"), help="Path to persist live signals")
    parser.add_argument("--signal-log-csv", type=str, default=str(DATA_DIR / "live_signals.csv"), help="CSV export path for live signals")
    parser.add_argument("--outcome-journal", type=str, default=str(DATA_DIR / "outcome_journal.jsonl"), help="Append-only journal of resolved trade outcomes")
    parser.add_argument("--outcome-journal-csv", type=str, default=str(DATA_DIR / "outcome_journal.csv"), help="CSV export path for resolved trade outcomes")
    parser.add_argument("--news-json", type=str, default="", help="Optional JSON economic calendar file for news avoidance")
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

    analyzer = ForexMT5Analyzer(
        symbol=args.symbol,
        timeframe=timeframe_value,
        bars=args.bars,
        min_rr=args.min_rr,
        setup_focus=args.setup_focus,
    )
    if args.news_json:
        analyzer.load_news_events(args.news_json)
    model_path = ForexMT5Analyzer.timeframe_model_path(str(MODEL_DIR), args.symbol.upper(), timeframe_key)

    run_count = 0
    try:
        while True:
            run_count += 1
            try:
                if os.path.exists(model_path):
                    analyzer.load_ml_model(model_path)
                if args.retrain_every and run_count % args.retrain_every == 1:
                    analyzer.connect()
                    try:
                        analyzer.retrain_recent_model(
                            timeframe_label=timeframe_key,
                            model_dir=str(MODEL_DIR),
                            months=args.retrain_months,
                            cycles=args.retrain_cycles,
                        )
                        analyzer.load_ml_model(model_path)
                    finally:
                        analyzer.disconnect()
                signal = analyzer.run()
                analyzer.log_live_signal(signal, args.signal_log)
                ForexMT5Analyzer.update_logged_signal_outcomes(args.signal_log, journal_path=args.outcome_journal)
                ForexMT5Analyzer.export_live_log_csv(args.signal_log, args.signal_log_csv)
                ForexMT5Analyzer.export_outcome_journal_csv(args.outcome_journal, args.outcome_journal_csv)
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
