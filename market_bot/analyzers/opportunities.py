"""Emerging future-opportunity & multi-day trend persistence tracker."""

from __future__ import annotations

from datetime import datetime, timezone
import pandas as pd

from market_bot.config import MarketProfile
from market_bot.indicators import atr, compute_daily_features, detect_liquidity_sweep, sma
from market_bot.models import FutureOpportunity, MarketRegime
from market_bot.storage import MarketMemoryStore


def _ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    return f"{n}{['th', 'st', 'nd', 'rd', 'th'][min(n % 10, 4)]}"


def scan_future_opportunities(
    profile: MarketProfile,
    daily_data: dict[str, pd.DataFrame],
    intraday_data: dict[str, pd.DataFrame],
    benchmark_df: pd.DataFrame | None,
    regime: MarketRegime,
    store: MarketMemoryStore,
) -> list[FutureOpportunity]:
    """Identify emerging setups BEFORE breakout triggers fire and track multi-day persistence."""
    now = datetime.now(timezone.utc).isoformat()
    improving_sectors = {
        s.sector for s in regime.sector_rankings if s.trend_status in ("LEADING", "IMPROVING")
    }
    opportunities: list[FutureOpportunity] = []

    for sym, df in daily_data.items():
        if sym.startswith("^") or len(df) < 120:
            continue
        sector = profile.sector_for(sym)
        feats = compute_daily_features(df, benchmark_df)
        last = feats.iloc[-1]
        close = df["close"]
        price = float(close.iloc[-1])
        atr14 = float(atr(df, 14).iloc[-1])
        sma50 = float(sma(close, 50).iloc[-1])
        sma200 = float(sma(close, 200).iloc[-1])
        high_20 = float(df["high"].tail(20).max())
        low_20 = float(df["low"].tail(20).min())

        # 1. VCP Tight Base Breakout Watch (near 20D/52W highs with contracting range)
        if (
            price > sma50 > sma200
            and float(last["vcp_contraction"]) <= 0.68
            and float(last["dist_52w_high"]) >= -0.10
            and price < high_20
        ):
            dist_pct = ((high_20 - price) / price) * 100.0
            if 0.3 <= dist_pct <= 5.5:
                setup = "VCP_BASE_BREAKOUT"
                persist = store.get_opportunity_persistence(profile.key, sym, setup) + 1
                readiness = round(
                    min(96.0, 66.0 + (1.0 - float(last["vcp_contraction"])) * 25.0 + max(0.0, float(last["rs_60d"]) * 80.0)),
                    1,
                )
                opportunities.append(
                    FutureOpportunity(
                        timestamp=now,
                        symbol=sym,
                        sector=sector,
                        horizon="longterm",
                        setup_type=setup,
                        readiness_score=readiness,
                        trigger_level=round(high_20 * 1.002, 2),
                        invalidation_level=round(max(low_20, price - 1.8 * atr14), 2),
                        current_price=round(price, 2),
                        distance_to_trigger_pct=round(dist_pct, 2),
                        persistence_days=persist,
                        thesis=(
                            f"Volatility contracting (VCP={float(last['vcp_contraction']):.2f}) within "
                            f"{abs(float(last['dist_52w_high']))*100:.1f}% of 52W high; breakout above {high_20:.2f} "
                            "on >1.5x RVOL triggers Stage-2 expansion."
                        ),
                    )
                )

        # 2. Volatility Squeeze (Bollinger Band compression with positive RS)
        if float(last["bb_squeeze"]) <= 0.22 and float(last["rs_20d"]) >= -0.01 and price > sma200:
            dist_pct = ((high_20 - price) / price) * 100.0
            setup = "VOLATILITY_SQUEEZE"
            persist = store.get_opportunity_persistence(profile.key, sym, setup) + 1
            readiness = round(
                min(94.0, 62.0 + (0.25 - float(last["bb_squeeze"])) * 100.0 + (8.0 if sector in improving_sectors else 0.0)),
                1,
            )
            opportunities.append(
                FutureOpportunity(
                    timestamp=now,
                    symbol=sym,
                    sector=sector,
                    horizon="intraday",
                    setup_type=setup,
                    readiness_score=readiness,
                    trigger_level=round(high_20, 2),
                    invalidation_level=round(low_20, 2),
                    current_price=round(price, 2),
                    distance_to_trigger_pct=round(max(0.0, dist_pct), 2),
                    persistence_days=persist,
                    thesis=(
                        f"Bollinger width at {_ordinal(int(round(float(last['bb_squeeze'])*100)))} percentile (tight coil) "
                        f"above 200DMA. Watch for high-RVOL expansion out of [{low_20:.2f}, {high_20:.2f}]."
                    ),
                )
            )

        # 3. Healthy Pullback in Strong Stage-2 Uptrend
        if (
            price > sma200
            and sma50 > sma200
            and float(last["rs_60d"]) > 0.03
            and -0.035 <= float(last["dist_sma20"]) <= 0.015
            and float(last["ret_5d"]) < 0.0
        ):
            trigger = float(df["high"].tail(3).max())
            dist_pct = max(0.0, ((trigger - price) / price) * 100.0)
            setup = "TREND_PULLBACK"
            persist = store.get_opportunity_persistence(profile.key, sym, setup) + 1
            readiness = round(min(92.0, 64.0 + float(last["rs_60d"]) * 120.0), 1)
            opportunities.append(
                FutureOpportunity(
                    timestamp=now,
                    symbol=sym,
                    sector=sector,
                    horizon="longterm",
                    setup_type=setup,
                    readiness_score=readiness,
                    trigger_level=round(trigger, 2),
                    invalidation_level=round(min(sma50, price - 1.75 * atr14), 2),
                    current_price=round(price, 2),
                    distance_to_trigger_pct=round(dist_pct, 2),
                    persistence_days=persist,
                    thesis=(
                        f"Outperforming leader (60D RS {float(last['rs_60d'])*100:+.1f}%) resting on 20DMA "
                        f"after controlled 5D dip. Reclaim of 3-day high ({trigger:.2f}) confirms resumption."
                    ),
                )
            )

        # 4. Intraday Liquidity Sweep Watch
        idf = intraday_data.get(sym)
        if idf is not None and len(idf) >= 20:
            sw_type, sw_str = detect_liquidity_sweep(idf, lookback=12)
            if sw_type != "NONE" and sw_str >= 0.50:
                setup = "LIQUIDITY_SWEEP_WATCH"
                persist = store.get_opportunity_persistence(profile.key, sym, setup) + 1
                recent_hi = float(idf["high"].tail(3).max())
                recent_lo = float(idf["low"].tail(3).min())
                trig = recent_hi if sw_type == "BULLISH_SWEEP" else recent_lo
                inv = recent_lo if sw_type == "BULLISH_SWEEP" else recent_hi
                dist_pct = abs(trig - price) / price * 100.0
                opportunities.append(
                    FutureOpportunity(
                        timestamp=now,
                        symbol=sym,
                        sector=sector,
                        horizon="intraday",
                        setup_type=setup,
                        readiness_score=round(60.0 + sw_str * 35.0, 1),
                        trigger_level=round(trig, 2),
                        invalidation_level=round(inv, 2),
                        current_price=round(price, 2),
                        distance_to_trigger_pct=round(dist_pct, 2),
                        persistence_days=persist,
                        thesis=(
                            f"Intraday {sw_type.replace('_', ' ').lower()} (strength {sw_str:.2f}) swept resting "
                            f"stops and snapped back. Follow-through past {trig:.2f} confirms institutional absorption."
                        ),
                    )
                )

    opportunities.sort(key=lambda o: (o.readiness_score, o.persistence_days), reverse=True)
    # Deduplicate to top setup per symbol+horizon while keeping rich coverage
    deduped: list[FutureOpportunity] = []
    seen: set[tuple[str, str]] = set()
    for opp in opportunities:
        key = (opp.symbol, opp.horizon)
        if key not in seen:
            seen.add(key)
            deduped.append(opp)

    top_opps = deduped[:15]
    store.record_opportunities(profile.key, top_opps)
    return top_opps
