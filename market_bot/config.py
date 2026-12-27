"""Configuration loader for market profiles, risk constraints, and optional paid data feeds."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = ROOT_DIR / "config" / "markets.json"
DEFAULT_DATA_DIR = ROOT_DIR / "data"
DEFAULT_REPORTS_DIR = ROOT_DIR / "reports"


@dataclass
class CostModel:
    intraday_roundtrip_bps: float = 12.0
    delivery_roundtrip_bps: float = 28.0
    slippage_bps: float = 6.0


@dataclass
class RiskConfig:
    max_risk_per_trade_pct: float = 1.0
    max_daily_loss_pct: float = 2.5
    min_risk_reward_ratio: float = 1.6
    max_single_position_pct: float = 15.0
    default_capital: float = 1_000_000.0


@dataclass
class MarketProfile:
    key: str
    name: str
    currency: str
    currency_symbol: str
    timezone: str
    benchmark: str
    volatility_index: str
    sectors: dict[str, list[str]]
    cost_model: CostModel = field(default_factory=CostModel)

    @property
    def symbols(self) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for sym_list in self.sectors.values():
            for sym in sym_list:
                if sym not in seen:
                    seen.add(sym)
                    result.append(sym)
        return result

    def sector_for(self, symbol: str) -> str:
        for sector, sym_list in self.sectors.items():
            if symbol in sym_list:
                return sector
        return "General"


@dataclass
class BotConfig:
    profile: MarketProfile
    risk: RiskConfig
    data_dir: Path = DEFAULT_DATA_DIR
    reports_dir: Path = DEFAULT_REPORTS_DIR
    provider: str = "yahoo"  # yahoo | polygon | kite
    enable_news: bool = True
    # Optional paid API keys loaded strictly from environment variables (never hardcoded)
    polygon_api_key: str | None = None
    kite_api_key: str | None = None
    kite_access_token: str | None = None
    finnhub_api_key: str | None = None
    newsapi_key: str | None = None

    @property
    def db_path(self) -> Path:
        return self.data_dir / "market_bot.db"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)


def load_raw_config(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def list_profiles(config_path: Path | None = None) -> list[str]:
    raw = load_raw_config(config_path)
    return list(raw.get("profiles", {}).keys())


def load_config(
    profile_name: str | None = None,
    config_path: Path | None = None,
    provider: str | None = None,
    enable_news: bool = True,
    data_dir: Path | None = None,
    reports_dir: Path | None = None,
) -> BotConfig:
    raw = load_raw_config(config_path)
    chosen_key = profile_name or raw.get("default_profile", "india_nse")
    profiles = raw.get("profiles", {})
    if chosen_key not in profiles:
        available = ", ".join(profiles.keys())
        raise ValueError(f"Unknown market profile '{chosen_key}'. Available: {available}")

    p = profiles[chosen_key]
    cost_raw = p.get("cost_model", {})
    profile = MarketProfile(
        key=chosen_key,
        name=p["name"],
        currency=p["currency"],
        currency_symbol=p["currency_symbol"],
        timezone=p["timezone"],
        benchmark=p["benchmark"],
        volatility_index=p.get("volatility_index", ""),
        sectors=p["sectors"],
        cost_model=CostModel(
            intraday_roundtrip_bps=float(cost_raw.get("intraday_roundtrip_bps", 12.0)),
            delivery_roundtrip_bps=float(cost_raw.get("delivery_roundtrip_bps", 28.0)),
            slippage_bps=float(cost_raw.get("slippage_bps", 6.0)),
        ),
    )

    r_raw = raw.get("risk_defaults", {})
    risk = RiskConfig(
        max_risk_per_trade_pct=float(r_raw.get("max_risk_per_trade_pct", 1.0)),
        max_daily_loss_pct=float(r_raw.get("max_daily_loss_pct", 2.5)),
        min_risk_reward_ratio=float(r_raw.get("min_risk_reward_ratio", 1.6)),
        max_single_position_pct=float(r_raw.get("max_single_position_pct", 15.0)),
        default_capital=float(r_raw.get("default_capital", 1_000_000.0)),
    )

    resolved_provider = provider or os.getenv("MARKET_BOT_PROVIDER", "yahoo")
    cfg = BotConfig(
        profile=profile,
        risk=risk,
        data_dir=data_dir or DEFAULT_DATA_DIR,
        reports_dir=reports_dir or DEFAULT_REPORTS_DIR,
        provider=resolved_provider,
        enable_news=enable_news,
        polygon_api_key=os.getenv("POLYGON_API_KEY"),
        kite_api_key=os.getenv("KITE_API_KEY"),
        kite_access_token=os.getenv("KITE_ACCESS_TOKEN"),
        finnhub_api_key=os.getenv("FINNHUB_API_KEY"),
        newsapi_key=os.getenv("NEWSAPI_KEY"),
    )
    cfg.ensure_dirs()
    return cfg
