"""Builds the self-contained `netlify_site/` publish bundle with live multi-market scans & walk-forward backtests."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from market_bot.config import DEFAULT_REPORTS_DIR, ROOT_DIR, list_profiles, load_config
from market_bot.engine import MarketIntelligenceEngine


def build_netlify_bundle(refresh_profiles: list[str] | None = None) -> Path:
    site_dir = ROOT_DIR / "netlify_site"
    assets_dir = site_dir / "assets"
    data_dir = site_dir / "data"
    ui_dir = ROOT_DIR / "market_bot" / "ui"

    assets_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy UI assets cleanly
    shutil.copy2(ui_dir / "index.html", site_dir / "index.html")
    shutil.copy2(ui_dir / "styles.css", assets_dir / "styles.css")
    shutil.copy2(ui_dir / "app.js", assets_dir / "app.js")

    # 2. Export profiles catalog
    profiles = list_profiles()
    details = []
    for p in profiles:
        cfg = load_config(profile_name=p, enable_news=False)
        details.append(
            {
                "key": p,
                "name": cfg.profile.name,
                "currency": cfg.profile.currency,
                "currency_symbol": cfg.profile.currency_symbol,
                "benchmark": cfg.profile.benchmark,
                "default_capital": cfg.risk.default_capital,
                "symbol_count": len(cfg.profile.symbols),
            }
        )
    (data_dir / "profiles.json").write_text(
        json.dumps({"profiles": profiles, "details": details, "default_profile": "india_nse"}, indent=2),
        encoding="utf-8",
    )

    # 3. Generate/export live intelligence brief + walk-forward backtests for every profile
    targets = refresh_profiles or profiles
    for prof in targets:
        print(f"[build_netlify_site] Processing profile: {prof} ...")
        cfg = load_config(profile_name=prof, enable_news=(prof == "india_nse"))
        engine = MarketIntelligenceEngine(cfg)

        existing_json = DEFAULT_REPORTS_DIR / f"latest_{prof}.json"
        if prof == "india_nse" and existing_json.exists():
            # Reuse fresh NSE report just generated if present, or refresh if missing
            shutil.copy2(existing_json, data_dir / f"latest_{prof}.json")
        else:
            brief = engine.run_daily_cycle()
            (data_dir / f"latest_{prof}.json").write_text(
                json.dumps(brief.to_dict(), indent=2), encoding="utf-8"
            )

        for horizon in ("longterm", "intraday"):
            bt = engine.run_backtest(horizon=horizon)
            (data_dir / f"backtest_{prof}_{horizon}.json").write_text(
                json.dumps(bt.to_dict(), indent=2), encoding="utf-8"
            )
            print(
                f"  -> backtest {prof}/{horizon}: ret={bt.total_return_pct:+.2f}% "
                f"(bench {bt.benchmark_return_pct:+.2f}%), PF={bt.profit_factor}"
            )

    print(f"[build_netlify_site] Bundle ready at: {site_dir}")
    return site_dir


if __name__ == "__main__":
    build_netlify_bundle()
