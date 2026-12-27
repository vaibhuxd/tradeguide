"""Builds the 100% static GitHub Pages bundle in `docs/` including pre-bundled OHLC charts for every company."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from market_bot.config import DEFAULT_DATA_DIR, DEFAULT_REPORTS_DIR, ROOT_DIR, list_profiles, load_config
from market_bot.engine import MarketIntelligenceEngine
from market_bot.web import _build_chart_payload


def build_github_pages(force_refresh: bool = False) -> Path:
    docs_dir = ROOT_DIR / "docs"
    assets_dir = docs_dir / "assets"
    data_dir = docs_dir / "data"
    ui_dir = ROOT_DIR / "market_bot" / "ui"
    netlify_data = ROOT_DIR / "netlify_site" / "data"

    assets_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 1. Copy upgraded plain-English UI + logo
    shutil.copy2(ui_dir / "index.html", docs_dir / "index.html")
    shutil.copy2(ui_dir / "styles.css", assets_dir / "styles.css")
    shutil.copy2(ui_dir / "app.js", assets_dir / "app.js")
    if (ui_dir / "logo.jpg").exists():
        shutil.copy2(ui_dir / "logo.jpg", assets_dir / "logo.jpg")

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

    # 3. Copy or generate latest intelligence, backtests, and pre-bundled charts per profile
    for prof in profiles:
        print(f"[build_github_pages] Bundling {prof} ...")
        cfg = load_config(profile_name=prof, enable_news=False)

        src_latest = netlify_data / f"latest_{prof}.json"
        if not force_refresh and src_latest.exists():
            shutil.copy2(src_latest, data_dir / f"latest_{prof}.json")
        else:
            eng = MarketIntelligenceEngine(cfg)
            brief = eng.run_daily_cycle()
            (data_dir / f"latest_{prof}.json").write_text(
                json.dumps(brief.to_dict(), indent=2), encoding="utf-8"
            )

        for hor in ("longterm", "intraday"):
            src_bt = netlify_data / f"backtest_{prof}_{hor}.json"
            if not force_refresh and src_bt.exists():
                shutil.copy2(src_bt, data_dir / f"backtest_{prof}_{hor}.json")
            else:
                eng = MarketIntelligenceEngine(cfg)
                bt = eng.run_backtest(horizon=hor)
                (data_dir / f"backtest_{prof}_{hor}.json").write_text(
                    json.dumps(bt.to_dict(), indent=2), encoding="utf-8"
                )

        # Pre-bundle compact OHLC + overlay charts for every tradable company (instant rendering on GitHub Pages!)
        chart_bundle: dict[str, dict] = {}
        tradable = [s for s in cfg.profile.symbols if not s.startswith("^")]
        for sym in tradable:
            for hor in ("longterm", "intraday"):
                try:
                    payload = _build_chart_payload(prof, sym, hor, DEFAULT_DATA_DIR, DEFAULT_REPORTS_DIR)
                    if payload.get("candles"):
                        # Keep compact last 75 candles for fast static page load
                        candles = payload["candles"][-75:]
                        overlays = {
                            k: v[-75:] for k, v in (payload.get("overlays") or {}).items()
                        }
                        chart_bundle[f"{hor}|{sym}"] = {"candles": candles, "overlays": overlays}
                except Exception:
                    continue
        (data_dir / f"charts_{prof}.json").write_text(
            json.dumps(chart_bundle, separators=(",", ":")), encoding="utf-8"
        )
        print(f"  -> bundled {len(chart_bundle)} instant charts for {prof}")

    print(f"[build_github_pages] GitHub Pages site ready in: {docs_dir}")
    return docs_dir


if __name__ == "__main__":
    build_github_pages(force_refresh="--refresh" in sys.argv)
