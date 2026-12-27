"""Builds the 100% static GitHub Pages bundle in `docs/` across all 8 global regions,
plus the 13,000+ Worldwide Public Company Directory (SEC EDGAR + NSE India + Global Blue Chips)
and the Verified Insider Filings & Corporate News Feed (`insider_feed.json`).
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from market_bot.config import DEFAULT_DATA_DIR, DEFAULT_REPORTS_DIR, ROOT_DIR, list_profiles, load_config
from market_bot.engine import MarketIntelligenceEngine
from market_bot.providers.insider import VerifiedInsiderProvider
from market_bot.web import _build_chart_payload


TOP_SEC_INSIDER_SYMBOLS: list[tuple[str, str]] = [
    ("NVDA", "NVIDIA"),
    ("AAPL", "Apple"),
    ("MSFT", "Microsoft"),
    ("META", "Meta Platforms"),
    ("AMZN", "Amazon"),
    ("GOOGL", "Google (Alphabet)"),
    ("TSLA", "Tesla"),
    ("AMD", "AMD"),
    ("NFLX", "Netflix"),
    ("JPM", "JPMorgan Chase"),
    ("GS", "Goldman Sachs"),
    ("V", "Visa"),
    ("WMT", "Walmart"),
    ("LLY", "Eli Lilly"),
    ("UNH", "UnitedHealth Group"),
    ("XOM", "Exxon Mobil"),
    ("COST", "Costco"),
    ("GE", "GE Aerospace"),
    ("PLTR", "Palantir Technologies"),
]

TOP_VERIFIED_NEWS_SYMBOLS: list[tuple[str, str]] = [
    ("HDFCBANK.NS", "HDFC Bank"),
    ("RELIANCE.NS", "Reliance Industries"),
    ("TCS.NS", "TCS"),
    ("INFY.NS", "Infosys"),
    ("HCLTECH.NS", "HCL Technologies"),
    ("TRENT.NS", "Trent Ltd"),
    ("ETERNAL.NS", "Zomato Eternal"),
    ("ICICIBANK.NS", "ICICI Bank"),
    ("SBIN.NS", "State Bank of India"),
    ("CIPLA.NS", "Cipla"),
    ("BHARTIARTL.NS", "Bharti Airtel"),
    ("ADANIENT.NS", "Adani Enterprises"),
    ("NVDA", "NVIDIA"),
    ("AAPL", "Apple"),
    ("MSFT", "Microsoft"),
    ("TSLA", "Tesla"),
    ("7203.T", "Toyota Motor"),
    ("ASML.AS", "ASML"),
    ("MC.PA", "LVMH"),
    ("005930.KS", "Samsung Electronics"),
    ("2330.TW", "TSMC"),
    ("BTC-USD", "Bitcoin"),
]


def build_world_directory(insider: VerifiedInsiderProvider, global_index: list[dict]) -> list[list[str]]:
    """Compile compact [symbol, name, country_or_exchange, cik] directory covering 13,000+ public companies."""
    rows: list[list[str]] = []
    seen: set[str] = set()

    # 1. Pre-analyzed 8-region leaders first
    for item in global_index:
        sym = item["symbol"]
        if sym in seen:
            continue
        seen.add(sym)
        rows.append([sym, item.get("name") or sym, item["profile_name"], ""])

    # 2. All ~10,300+ official SEC EDGAR public companies (US + Global ADRs from 45+ countries)
    try:
        sec_dir = insider.load_sec_company_directory()
        for ticker, info in sec_dir.items():
            if ticker in seen:
                # Backfill CIK onto pre-analyzed entries so GitHub Pages can fetch live SEC Form 4s directly!
                for r in rows:
                    if r[0] == ticker:
                        r[3] = info["cik"]
                        break
                continue
            seen.add(ticker)
            rows.append([ticker, info["name"], "US / Global ADR (SEC)", info["cik"]])
    except Exception as exc:
        print(f"  [warn] SEC directory fetch failed: {exc}")

    # 3. All ~2,660+ official NSE India listed companies
    try:
        nse_rows = insider.load_nse_company_directory()
        for nr in nse_rows:
            sym = nr["symbol"]
            if sym in seen:
                continue
            seen.add(sym)
            rows.append([sym, nr["name"], nr["country"], ""])
    except Exception as exc:
        print(f"  [warn] NSE directory fetch failed: {exc}")

    return rows


def build_github_pages(force_refresh: bool = False, skip_regions_if_present: bool = False) -> Path:
    docs_dir = ROOT_DIR / "docs"
    assets_dir = docs_dir / "assets"
    data_dir = docs_dir / "data"
    ui_dir = ROOT_DIR / "market_bot" / "ui"

    assets_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 1. Copy upgraded UI + logo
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

    # 3. Build or reuse 8 global regions + global index
    global_index: list[dict] = []
    seen_global: set[tuple[str, str]] = set()

    for prof in profiles:
        latest_path = data_dir / f"latest_{prof}.json"
        charts_path = data_dir / f"charts_{prof}.json"
        cfg = load_config(profile_name=prof, enable_news=False)

        if skip_regions_if_present and not force_refresh and latest_path.exists() and charts_path.exists():
            brief_dict = json.loads(latest_path.read_text(encoding="utf-8"))
        else:
            print(f"[build_github_pages] Building global region: {prof} ...")
            eng = MarketIntelligenceEngine(cfg)
            brief = eng.run_daily_cycle()
            brief_dict = brief.to_dict()
            latest_path.write_text(json.dumps(brief_dict, indent=2), encoding="utf-8")

            for hor in ("longterm", "intraday"):
                try:
                    bt = eng.run_backtest(horizon=hor)
                    (data_dir / f"backtest_{prof}_{hor}.json").write_text(
                        json.dumps(bt.to_dict(), indent=2), encoding="utf-8"
                    )
                except Exception as exc:
                    print(f"  [warn] backtest {prof}/{hor} skipped: {exc}")

            chart_bundle: dict[str, dict] = {}
            tradable = [s for s in cfg.profile.symbols if not s.startswith("^")]
            for sym in tradable:
                for hor in ("longterm", "intraday"):
                    try:
                        payload = _build_chart_payload(prof, sym, hor, DEFAULT_DATA_DIR, DEFAULT_REPORTS_DIR)
                        if payload.get("candles"):
                            candles = payload["candles"][-70:]
                            overlays = {k: v[-70:] for k, v in (payload.get("overlays") or {}).items()}
                            chart_bundle[f"{hor}|{sym}"] = {"candles": candles, "overlays": overlays}
                    except Exception:
                        continue
            charts_path.write_text(json.dumps(chart_bundle, separators=(",", ":")), encoding="utf-8")

        for t in brief_dict.get("all_longterm", []) + brief_dict.get("all_intraday", []):
            key = (prof, t["symbol"])
            if key in seen_global:
                continue
            seen_global.add(key)
            global_index.append(
                {
                    "profile": prof,
                    "profile_name": cfg.profile.name,
                    "symbol": t["symbol"],
                    "sector": t["sector"],
                    "price": t["current_price"],
                    "action": t["action"],
                    "horizon": t["horizon"],
                }
            )

    (data_dir / "global_index.json").write_text(
        json.dumps(global_index, separators=(",", ":")), encoding="utf-8"
    )

    # 4. Build 13,000+ Worldwide Public Company Directory (SEC EDGAR + NSE India + Global Leaders)
    insider = VerifiedInsiderProvider(cache_dir=DEFAULT_DATA_DIR / "cache")
    print("[build_github_pages] Building 13,000+ Worldwide Company Directory ...")
    world_dir = build_world_directory(insider, global_index)
    (data_dir / "world_directory.json").write_text(
        json.dumps(world_dir, separators=(",", ":")), encoding="utf-8"
    )
    print(f"  -> world_directory.json: {len(world_dir):,} public companies worldwide")

    # 5. Build Verified Insider Filings (Official SEC Form 4 XML) & Corporate Catalyst News Feed
    print("[build_github_pages] Fetching real SEC Form 4 insider filings & verified corporate news ...")
    insider_feed = insider.build_global_insider_feed(TOP_SEC_INSIDER_SYMBOLS, TOP_VERIFIED_NEWS_SYMBOLS)
    (data_dir / "insider_feed.json").write_text(
        json.dumps(insider_feed, indent=2), encoding="utf-8"
    )
    print(
        f"  -> insider_feed.json: {len(insider_feed['filings'])} official SEC Form 4 filings, "
        f"{len(insider_feed['news'])} verified corporate/promoter news items"
    )

    print(f"[build_github_pages] Complete global bundle ready in: {docs_dir}")
    return docs_dir


if __name__ == "__main__":
    build_github_pages(
        force_refresh="--refresh" in sys.argv,
        skip_regions_if_present="--fast" in sys.argv,
    )
