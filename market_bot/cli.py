"""Command-line interface for the Institutional Market Analysis & Continuous Mistake-Learning Bot."""

from __future__ import annotations

import argparse
import json
import sys

from market_bot.config import list_profiles, load_config
from market_bot.engine import MarketIntelligenceEngine
from market_bot.reporter import print_backtest_summary, print_brief, print_learning_report
from market_bot.web import start_dashboard_server


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--profile", "-p", default="india_nse", help="Market profile (india_nse, us_markets, global_multi_asset)")
    parser.add_argument("--capital", "-c", type=float, default=None, help="Trading capital for exact share sizing & risk limits")
    parser.add_argument("--provider", default=None, choices=["yahoo", "polygon", "kite"], help="Market data provider")
    parser.add_argument("--no-news", action="store_true", help="Skip live news RSS catalyst fetch for faster scans")
    parser.add_argument("--json", action="store_true", help="Output raw JSON to stdout")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="market-bot",
        description="Institutional Dual-Horizon Trade-Ticket & Continuous Mistake-Learning Bot",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run full daily learning cycle, regime scan, ready-to-execute trade tickets, and radar")
    _add_common_args(p_run)
    p_run.add_argument("--top", type=int, default=6, help="Number of top trade tickets per horizon")
    p_run.add_argument("--alert", action="store_true", help="Dispatch Telegram/Webhook alerts if configured")

    p_intra = sub.add_parser("intraday", help="Scan intraday (15m) microstructure setups and prepare intraday trade tickets")
    _add_common_args(p_intra)
    p_intra.add_argument("--top", type=int, default=8, help="Number of top intraday tickets")

    p_long = sub.add_parser("longterm", help="Scan long-term Stage-2/VCP/RS setups and prepare position tickets")
    _add_common_args(p_long)
    p_long.add_argument("--top", type=int, default=8, help="Number of top long-term tickets")

    p_learn = sub.add_parser("learn", help="Grade past tickets, classify Type A-D mistakes, recalibrate stops & retrain meta-models")
    _add_common_args(p_learn)

    p_bt = sub.add_parser("backtest", help="Run realistic cost-aware walk-forward historical backtest")
    _add_common_args(p_bt)
    p_bt.add_argument("--horizon", choices=["longterm", "intraday"], default="longterm")

    p_serve = sub.add_parser("serve", help="Launch local interactive web dashboard")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--profile", "-p", default="india_nse")

    sub.add_parser("profiles", help="List available market profiles")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "profiles":
        for name in list_profiles():
            cfg = load_config(profile_name=name)
            print(f"{name:20s} | {cfg.profile.name} ({len(cfg.profile.symbols)} symbols, bench={cfg.profile.benchmark})")
        return 0

    if args.command == "serve":
        start_dashboard_server(host=args.host, port=args.port, default_profile=args.profile)
        return 0

    cfg = load_config(
        profile_name=args.profile,
        provider=args.provider,
        enable_news=not args.no_news,
    )
    engine = MarketIntelligenceEngine(cfg)

    if args.command == "learn":
        report = engine.run_learning_only()
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print_learning_report(report)
        return 0

    if args.command == "backtest":
        bt = engine.run_backtest(horizon=args.horizon, initial_capital=args.capital)
        if args.json:
            print(json.dumps(bt.to_dict(), indent=2))
        else:
            print_backtest_summary(bt, cfg.profile.currency_symbol)
        return 0

    if args.command in ("run", "intraday", "longterm"):
        brief = engine.run_daily_cycle(
            capital=args.capital,
            top_n=getattr(args, "top", 6),
            send_alerts=getattr(args, "alert", False),
        )
        if args.json:
            print(json.dumps(brief.to_dict(), indent=2))
        else:
            horizon_filter = None if args.command == "run" else args.command
            print_brief(brief, horizon_filter=horizon_filter)
            print(f"\nSaved Markdown & JSON reports to: {cfg.reports_dir}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
