"""Market regime classifier and 'Where to Trade' sector rotation engine."""

from __future__ import annotations

from datetime import datetime, timezone
import numpy as np
import pandas as pd

from market_bot.config import MarketProfile
from market_bot.indicators import annualized_volatility, sma
from market_bot.models import MarketRegime, SectorAssessment


def analyze_market_regime(
    profile: MarketProfile,
    daily_data: dict[str, pd.DataFrame],
    benchmark_df: pd.DataFrame | None,
    vol_df: pd.DataFrame | None = None,
) -> MarketRegime:
    now = datetime.now(timezone.utc).isoformat()

    # 1. Benchmark trend analysis
    bench_price = 0.0
    bench_ret20 = 0.0
    bench_ret60 = 0.0
    bench_trend = "NEUTRAL_CHOP"

    if benchmark_df is not None and len(benchmark_df) >= 60:
        close = benchmark_df["close"]
        bench_price = float(close.iloc[-1])
        sma50 = float(sma(close, 50).iloc[-1])
        sma200_series = sma(close, 200)
        sma200 = float(sma200_series.iloc[-1])
        sma200_prev = float(sma200_series.iloc[-21]) if len(sma200_series) > 21 else sma200
        bench_ret20 = float(close.iloc[-1] / close.iloc[-21] - 1.0) * 100.0
        bench_ret60 = float(close.iloc[-1] / close.iloc[-61] - 1.0) * 100.0

        if bench_price > sma50 and bench_price > sma200 and sma200 >= sma200_prev * 0.995:
            bench_trend = "BULLISH"
        elif bench_price < sma50 and bench_price < sma200:
            bench_trend = "BEARISH"
        else:
            bench_trend = "NEUTRAL_CHOP"

    # 2. Volatility regime via VIX (or realized benchmark volatility fallback)
    vol_val: float | None = None
    vol_regime = "NORMAL_VOL"
    if vol_df is not None and not vol_df.empty:
        vol_val = round(float(vol_df["close"].iloc[-1]), 2)
        if vol_val >= 22.0:
            vol_regime = "HIGH_VOL_STRESS"
        elif vol_val <= 13.5:
            vol_regime = "LOW_VOL"
        else:
            vol_regime = "NORMAL_VOL"
    elif benchmark_df is not None and len(benchmark_df) >= 25:
        rvol = float(annualized_volatility(benchmark_df["close"], 20).iloc[-1]) * 100.0
        vol_val = round(rvol, 2)
        if rvol >= 24.0:
            vol_regime = "HIGH_VOL_STRESS"
        elif rvol <= 12.0:
            vol_regime = "LOW_VOL"
        else:
            vol_regime = "NORMAL_VOL"

    # 3. Market breadth across tradable universe
    above_50 = 0
    above_200 = 0
    counted = 0
    for sym, df in daily_data.items():
        if sym.startswith("^") or len(df) < 60:
            continue
        c = df["close"]
        p = float(c.iloc[-1])
        s50 = float(sma(c, 50).iloc[-1])
        s200 = float(sma(c, 200).iloc[-1])
        counted += 1
        if p > s50:
            above_50 += 1
        if p > s200:
            above_200 += 1

    breadth_50 = round((above_50 / max(1, counted)) * 100.0, 1)
    breadth_200 = round((above_200 / max(1, counted)) * 100.0, 1)

    # 4. Sector rotation assessment ("Where to Trade")
    sector_rankings: list[SectorAssessment] = []
    for sector, symbols in profile.sectors.items():
        r20s: list[float] = []
        r60s: list[float] = []
        ab50 = 0
        valid = 0
        for sym in symbols:
            df = daily_data.get(sym)
            if df is None or len(df) < 65:
                continue
            c = df["close"]
            r20s.append(float(c.iloc[-1] / c.iloc[-21] - 1.0) * 100.0)
            r60s.append(float(c.iloc[-1] / c.iloc[-61] - 1.0) * 100.0)
            if float(c.iloc[-1]) > float(sma(c, 50).iloc[-1]):
                ab50 += 1
            valid += 1
        if valid == 0:
            continue
        avg20 = float(np.mean(r20s))
        avg60 = float(np.mean(r60s))
        rs20 = avg20 - bench_ret20
        rs60 = avg60 - bench_ret60
        rs_vs_bench = rs20 * 0.55 + rs60 * 0.45
        sec_breadth = (ab50 / valid) * 100.0
        score = round(rs_vs_bench * 1.8 + (sec_breadth - 50.0) * 0.35 + avg20 * 0.4, 2)

        # Standard institutional Relative Rotation Graph (RRG) quadrants
        if rs20 > 0 and rs60 > 0:
            status = "LEADING"
        elif rs20 > 0 and rs60 <= 0:
            status = "IMPROVING"
        elif rs20 <= 0 and rs60 > 0:
            status = "WEAKENING"
        else:
            status = "LAGGING"

        sector_rankings.append(
            SectorAssessment(
                sector=sector,
                symbols=symbols,
                avg_return_20d=round(avg20, 2),
                avg_return_60d=round(avg60, 2),
                relative_strength_vs_bench=round(rs_vs_bench, 2),
                breadth_above_50dma=round(sec_breadth, 1),
                trend_status=status,
                score=score,
            )
        )

    sector_rankings.sort(key=lambda s: s.score, reverse=True)

    # 5. Synthesize actionable stance and risk cap
    if bench_trend == "BULLISH" and vol_regime != "HIGH_VOL_STRESS" and breadth_50 >= 55.0:
        intraday_style = "Momentum Breakouts (ORB) & VWAP Pullback Longs in Leading Sectors"
        longterm_stance = "Constructive Risk-On — Accumulate Stage-2 Leaders on VCP Breakouts / Pullbacks"
        risk_cap = 100.0
    elif bench_trend == "BEARISH" or vol_regime == "HIGH_VOL_STRESS":
        intraday_style = "Selective Liquidity-Sweep Reversals & Breakdown Shorts; Cut Position Size 50%"
        longterm_stance = "Defensive Capital Preservation — Hold Cash/Gold Hedges; Avoid Weak Laggards"
        risk_cap = 40.0
    else:
        intraday_style = "Auction Market Mean-Reversion Around VWAP ±1.5σ & Confirmed Liquidity Sweeps"
        longterm_stance = "Selective Stock-Picking — Focus Strictly on High-RS Leading/Improving Sectors"
        risk_cap = 70.0

    where_to_trade: list[str] = []
    leaders = [s for s in sector_rankings if s.trend_status in ("LEADING", "IMPROVING")]
    laggards = [s for s in sector_rankings if s.trend_status == "LAGGING"]
    if leaders:
        top_names = ", ".join(f"{s.sector} (RS {s.relative_strength_vs_bench:+.1f}%)" for s in leaders[:3])
        where_to_trade.append(f"Long Focus: {top_names}")
    if laggards and bench_trend != "BULLISH":
        bot_names = ", ".join(f"{s.sector} (RS {s.relative_strength_vs_bench:+.1f}%)" for s in laggards[-2:])
        where_to_trade.append(f"Short / Avoid Focus: {bot_names}")
    elif laggards:
        bot_names = ", ".join(s.sector for s in laggards[-2:])
        where_to_trade.append(f"Underweight / Avoid Longs: {bot_names}")
    where_to_trade.append(
        f"Breadth: {breadth_50:.0f}% above 50DMA, {breadth_200:.0f}% above 200DMA | Exposure Cap: {risk_cap:.0f}%"
    )

    return MarketRegime(
        timestamp=now,
        profile=profile.key,
        benchmark_symbol=profile.benchmark,
        benchmark_price=round(bench_price, 2),
        benchmark_trend=bench_trend,
        volatility_regime=vol_regime,
        volatility_value=vol_val,
        breadth_above_50dma=breadth_50,
        breadth_above_200dma=breadth_200,
        recommended_intraday_style=intraday_style,
        recommended_longterm_stance=longterm_stance,
        where_to_trade=where_to_trade,
        risk_exposure_cap_pct=risk_cap,
        sector_rankings=sector_rankings,
    )
