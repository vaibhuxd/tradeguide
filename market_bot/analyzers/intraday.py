"""Institutional Intraday Trade-Ticket Engine (AMT VWAP, ORB, Liquidity Sweeps, RVOL & Fractional Kelly)."""

from __future__ import annotations

from datetime import datetime, timezone
import numpy as np
import pandas as pd

from market_bot.config import BotConfig
from market_bot.indicators import (
    atr,
    bollinger_bands,
    detect_liquidity_sweep,
    ema,
    fractional_kelly_fraction,
    relative_volume,
    rsi,
    session_vwap_bands,
    sma,
)
from market_bot.models import AdaptiveParameters, MarketRegime, NewsSummary, TradeTicket


DEFAULT_INTRADAY_WEIGHTS: dict[str, float] = {
    "vwap_structure": 0.22,
    "orb_breakout": 0.20,
    "liquidity_sweep": 0.16,
    "ema_momentum": 0.16,
    "rvol_confirmation": 0.12,
    "htf_alignment": 0.09,
    "news_catalyst": 0.05,
}


def _clip(v: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return float(max(lo, min(hi, v)))


def analyze_intraday_symbol(
    symbol: str,
    sector: str,
    intraday_df: pd.DataFrame,
    daily_df: pd.DataFrame | None,
    regime: MarketRegime,
    config: BotConfig,
    adaptive: AdaptiveParameters,
    meta_probability: float,
    capital: float,
    news: NewsSummary | None = None,
) -> TradeTicket | None:
    """Prepare a complete intraday trade ticket using microstructure, AMT VWAP, ORB, and MAE-informed stops."""
    if intraday_df is None or len(intraday_df) < 25:
        return None

    df = intraday_df.sort_index().copy()
    close = df["close"]
    price = float(close.iloc[-1])
    if price <= 0:
        return None

    # Session isolation (latest trading day in the intraday series)
    latest_date = df.index[-1].date()
    session_df = df[df.index.date == latest_date]
    prev_df = df[df.index.date < latest_date]
    if len(session_df) < 3:
        session_df = df.iloc[-12:]

    # Core intraday indicators
    vwap_df = session_vwap_bands(df)
    vwap_now = float(vwap_df["vwap"].iloc[-1])
    vwap_z = float(vwap_df["vwap_z"].iloc[-1])
    ema9 = float(ema(close, 9).iloc[-1])
    ema21 = float(ema(close, 21).iloc[-1])
    rsi14 = float(rsi(close, 14).iloc[-1])
    atr14 = float(atr(df, 14).iloc[-1])
    atr_pct = (atr14 / price) * 100.0
    # Ignore 0-volume post-close auction ticks when computing intraday RVOL
    nonzero_vol = df["volume"][df["volume"] > 0]
    if len(nonzero_vol) >= 6:
        rvol_series = relative_volume(nonzero_vol, 20)
        rvol_now = float(rvol_series.tail(3).mean())
    else:
        rvol_now = float(relative_volume(df["volume"], 20).iloc[-1])
    _, _, _, bb_width = bollinger_bands(close, 20, 2.0)
    squeeze_pct = float(bb_width.rolling(min(60, len(bb_width)), min_periods=10).rank(pct=True).iloc[-1])

    # Opening Range (first 2 bars = 30 min on 15m timeframe)
    orb_bars = session_df.iloc[: min(2, len(session_df))]
    orb_high = float(orb_bars["high"].max())
    orb_low = float(orb_bars["low"].min())
    session_high = float(session_df["high"].max())
    session_low = float(session_df["low"].min())

    # Previous Day High / Low (PDH / PDL)
    pdh = float(prev_df["high"].iloc[-25:].max()) if not prev_df.empty else session_high
    pdl = float(prev_df["low"].iloc[-25:].min()) if not prev_df.empty else session_low

    # Institutional Liquidity Sweep detection
    sweep_type, sweep_strength = detect_liquidity_sweep(df, lookback=12)

    # Higher-Timeframe (HTF) Daily alignment
    htf_score = 0.0
    if daily_df is not None and len(daily_df) >= 50:
        d_close = daily_df["close"]
        d_sma20 = float(sma(d_close, 20).iloc[-1])
        d_sma50 = float(sma(d_close, 50).iloc[-1])
        if price > d_sma20 > d_sma50:
            htf_score = 0.85
        elif price < d_sma20 < d_sma50:
            htf_score = -0.85
        elif price > d_sma50:
            htf_score = 0.35
        else:
            htf_score = -0.35

    # Normalized factor scores in [-1, +1]
    # 1. VWAP structure: bullish when reclaiming/holding above VWAP without extreme overextension (>2.2σ)
    if -0.2 <= vwap_z <= 1.5:
        vwap_score = _clip(0.3 + vwap_z * 0.45)
    elif vwap_z > 2.2:
        vwap_score = -0.25  # overextended above value
    elif -1.5 <= vwap_z < -0.2:
        vwap_score = _clip(-0.3 + vwap_z * 0.45)
    elif vwap_z < -2.2:
        vwap_score = 0.25  # stretched below value (mean-reversion watch)
    else:
        vwap_score = _clip(vwap_z * 0.3)

    # 2. ORB + PDH/PDL breakout
    if price > orb_high and price > vwap_now:
        orb_score = 0.85 if price > pdh else 0.65
    elif price < orb_low and price < vwap_now:
        orb_score = -0.85 if price < pdl else -0.65
    else:
        orb_score = 0.0

    # 3. Liquidity sweep (stop hunt + reversal)
    if sweep_type == "BULLISH_SWEEP":
        sweep_score = sweep_strength
    elif sweep_type == "BEARISH_SWEEP":
        sweep_score = -sweep_strength
    else:
        sweep_score = 0.0

    # 4. EMA 9/21 + RSI momentum
    ema_gap = (ema9 - ema21) / max(atr14, 1e-6)
    rsi_norm = (rsi14 - 50.0) / 30.0
    ema_mom_score = _clip(0.65 * np.tanh(ema_gap) + 0.35 * _clip(rsi_norm))

    # 5. Relative Volume directional confirmation
    raw_dir = np.sign(vwap_score + orb_score + sweep_score + ema_mom_score)
    rvol_strength = _clip((rvol_now - 0.85) / 1.4, -0.5, 1.0)
    rvol_score = float(raw_dir * rvol_strength) if raw_dir != 0 else 0.0

    # 6. News & catalyst sentiment
    news_sent = news.avg_sentiment if news else 0.0
    catalysts = news.catalysts if news else []

    factor_scores = {
        "vwap_structure": round(vwap_score, 4),
        "orb_breakout": round(orb_score, 4),
        "liquidity_sweep": round(sweep_score, 4),
        "ema_momentum": round(ema_mom_score, 4),
        "rvol_confirmation": round(rvol_score, 4),
        "htf_alignment": round(htf_score, 4),
        "news_catalyst": round(news_sent, 4),
    }

    weights = adaptive.intraday_weights or DEFAULT_INTRADAY_WEIGHTS
    composite = sum(factor_scores[k] * weights.get(k, 0.0) for k in factor_scores)

    # Determine primary direction and setup archetype
    if composite >= 0.14:
        direction = "LONG"
    elif composite <= -0.14:
        direction = "SHORT"
    else:
        direction = "NEUTRAL"

    if direction == "LONG":
        if sweep_type == "BULLISH_SWEEP" and sweep_strength >= 0.45:
            archetype = "LIQUIDITY_SWEEP_LONG"
        elif price > orb_high and rvol_now >= adaptive.min_rvol_gate:
            archetype = "ORB_VOLUME_BREAKOUT"
        elif abs(price - vwap_now) <= 0.75 * atr14 and ema9 >= ema21:
            archetype = "VWAP_RECLAIM_LONG"
        else:
            archetype = "INTRADAY_MOMENTUM_LONG"
    elif direction == "SHORT":
        if sweep_type == "BEARISH_SWEEP" and sweep_strength >= 0.45:
            archetype = "LIQUIDITY_SWEEP_SHORT"
        elif price < orb_low and rvol_now >= adaptive.min_rvol_gate:
            archetype = "ORB_VOLUME_BREAKDOWN"
        elif abs(price - vwap_now) <= 0.75 * atr14 and ema9 <= ema21:
            archetype = "VWAP_REJECTION_SHORT"
        else:
            archetype = "INTRADAY_MOMENTUM_SHORT"
    else:
        archetype = "BALANCED_NO_EDGE"

    # Key levels: MAE-calibrated stop-loss + asymmetric targets
    stop_mult = max(0.9, min(2.4, adaptive.intraday_atr_stop_mult))
    eff_atr = max(atr14, price * 0.0025)
    if direction == "LONG":
        entry_lo = round(price - 0.15 * eff_atr, 2)
        entry_hi = round(price + 0.20 * eff_atr, 2)
        structural_sl = min(vwap_now - 0.4 * eff_atr, session_low - 0.15 * eff_atr)
        atr_sl = price - stop_mult * eff_atr
        # Never place stop excessively tight (<0.8*ATR) or excessively wide (>2.5*ATR)
        stop_loss = round(max(price - 2.4 * eff_atr, min(price - 0.85 * eff_atr, max(structural_sl, atr_sl))), 2)
        risk_unit = max(price - stop_loss, eff_atr * 0.6)
        target_1 = round(price + 1.45 * risk_unit, 2)
        target_2 = round(price + 2.45 * risk_unit, 2)
    elif direction == "SHORT":
        entry_lo = round(price - 0.20 * eff_atr, 2)
        entry_hi = round(price + 0.15 * eff_atr, 2)
        structural_sl = max(vwap_now + 0.4 * eff_atr, session_high + 0.15 * eff_atr)
        atr_sl = price + stop_mult * eff_atr
        stop_loss = round(min(price + 2.4 * eff_atr, max(price + 0.85 * eff_atr, min(structural_sl, atr_sl))), 2)
        risk_unit = max(stop_loss - price, eff_atr * 0.6)
        target_1 = round(price - 1.45 * risk_unit, 2)
        target_2 = round(price - 2.45 * risk_unit, 2)
    else:
        entry_lo = round(price * 0.998, 2)
        entry_hi = round(price * 1.002, 2)
        stop_loss = round(price - stop_mult * eff_atr, 2)
        risk_unit = max(price - stop_loss, eff_atr)
        target_1 = round(price + 1.5 * risk_unit, 2)
        target_2 = round(price + 2.5 * risk_unit, 2)

    rr_t1 = round(abs(target_1 - price) / max(risk_unit, 1e-6), 2)
    rr_t2 = round(abs(target_2 - price) / max(risk_unit, 1e-6), 2)

    # Transaction friction check (cost in price units)
    total_cost_bps = config.profile.cost_model.intraday_roundtrip_bps + config.profile.cost_model.slippage_bps
    cost_in_r = (price * (total_cost_bps / 10_000.0)) / max(risk_unit, 1e-6)

    # Effective probability (for shorts, invert long-side meta-probability cleanly)
    eff_prob = meta_probability if direction == "LONG" else (1.0 - meta_probability if direction == "SHORT" else 0.5)
    eff_prob = float(max(0.25, min(0.82, eff_prob)))

    # Blended target payoff assuming 50% scale-out at T1 and 50% runner to T2
    blended_payoff_r = 0.5 * rr_t1 + 0.5 * rr_t2
    expected_r_net = round((eff_prob * blended_payoff_r) - ((1.0 - eff_prob) * 1.0) - cost_in_r, 3)

    # --- Strict Feasibility Gate (0–100) ---
    avg_bar_dollar_vol = float((df["close"] * df["volume"]).tail(20).mean())
    liq_pts = 25.0 if avg_bar_dollar_vol >= 2_500_000 else (18.0 if avg_bar_dollar_vol >= 500_000 else 8.0)
    cost_pts = 20.0 if cost_in_r <= 0.12 else (12.0 if cost_in_r <= 0.22 else 4.0)
    vol_pts = 15.0 if 0.20 <= atr_pct <= 2.20 else 7.0
    rvol_pts = 15.0 if rvol_now >= adaptive.min_rvol_gate else (10.0 if rvol_now >= 0.90 else 4.0)
    htf_aligned = (direction == "LONG" and htf_score >= 0) or (direction == "SHORT" and htf_score <= 0)
    regime_pts = 15.0 if htf_aligned else 7.0
    rr_pts = 10.0 if rr_t2 >= config.risk.min_risk_reward_ratio else 3.0
    feasibility = round(min(100.0, liq_pts + cost_pts + vol_pts + rvol_pts + regime_pts + rr_pts), 1)

    conviction = round(
        max(0.0, min(100.0, 50.0 + abs(composite) * 55.0 + (eff_prob - 0.5) * 40.0 + (feasibility - 70.0) * 0.25)),
        1,
    )

    # Fractional Kelly position sizing (strictly capped by risk & regime exposure)
    kelly_scale = adaptive.kelly_scale * (0.5 if adaptive.circuit_breaker_active else 1.0)
    regime_mult = regime.risk_exposure_cap_pct / 100.0
    max_risk_frac = (config.risk.max_risk_per_trade_pct / 100.0) * regime_mult
    raw_kelly, capped_risk_frac = fractional_kelly_fraction(
        win_prob=eff_prob,
        payoff_ratio=blended_payoff_r,
        kelly_scale=kelly_scale,
        max_risk_fraction=max_risk_frac,
    )
    if direction == "NEUTRAL" or expected_r_net <= 0.05:
        capped_risk_frac = 0.0
        raw_kelly = 0.0

    # Risk-based share count: Risk_Amount / Risk_Per_Share, also capped by max_single_position_pct
    risk_budget = capital * capped_risk_frac
    qty_by_risk = int(risk_budget // max(risk_unit, 1e-6)) if risk_budget > 0 else 0
    max_pos_capital = capital * (config.risk.max_single_position_pct / 100.0) * regime_mult
    qty_by_cap = int(max_pos_capital // price)
    suggested_qty = max(0, min(qty_by_risk, qty_by_cap))
    capital_required = round(suggested_qty * price, 2)
    max_loss_amount = round(suggested_qty * risk_unit, 2)
    pos_pct = round((capital_required / max(capital, 1.0)) * 100.0, 2)

    # Final Action classification
    if (
        direction in ("LONG", "SHORT")
        and feasibility >= adaptive.min_feasibility_gate
        and expected_r_net >= 0.12
        and conviction >= 60.0
        and not adaptive.circuit_breaker_active
    ):
        action = f"READY_{direction}"
    elif direction in ("LONG", "SHORT") and feasibility >= 60.0 and expected_r_net > 0.0:
        action = "WATCHLIST"
    else:
        action = "AVOID" if direction != "NEUTRAL" else "WATCHLIST"

    reasons: list[str] = []
    if archetype.startswith("LIQUIDITY_SWEEP"):
        reasons.append(f"Institutional {sweep_type.replace('_', ' ').lower()} detected (strength {sweep_strength:.2f})")
    if abs(orb_score) >= 0.65:
        reasons.append(f"Session Opening Range {'breakout above' if orb_score > 0 else 'breakdown below'} {orb_high if orb_score > 0 else orb_low:.2f}")
    reasons.append(f"Price vs VWAP ({vwap_now:.2f}): {vwap_z:+.2f}σ | EMA9/21 {'bullish' if ema9 > ema21 else 'bearish'} | RSI(14)={rsi14:.1f}")
    reasons.append(f"RVOL={rvol_now:.2f}x | Intraday ATR={atr14:.2f} ({atr_pct:.2f}%) | Net Expected R={expected_r_net:+.2f}R")
    if squeeze_pct <= 0.25:
        reasons.append("Bollinger volatility compression active — expansion energy primed")
    if catalysts:
        reasons.append(f"News catalysts: {', '.join(catalysts)} (sentiment {news_sent:+.2f})")

    invalidation_rules = [
        f"Abort if price gaps/opens outside entry band [{entry_lo:.2f}, {entry_hi:.2f}] before fill",
        f"Hard exit immediately if price touches stop-loss {stop_loss:.2f} (1R = {risk_unit:.2f})",
        f"Move stop to breakeven ({price:.2f}) after booking 50% at Target 1 ({target_1:.2f})",
        f"Do not enter during low-liquidity midday chop if RVOL drops below {adaptive.min_rvol_gate:.2f}x",
    ]

    risks: list[str] = []
    if not htf_aligned:
        risks.append("Counter-trend vs higher-timeframe daily structure — take quicker profits at T1")
    if regime.volatility_regime == "HIGH_VOL_STRESS":
        risks.append("High-volatility stress regime — slippage risk elevated, size reduced")
    if cost_in_r > 0.18:
        risks.append(f"Friction is {cost_in_r:.2f}R per trade — use limit orders inside entry zone")
    if adaptive.circuit_breaker_active:
        risks.append(f"CIRCUIT BREAKER ACTIVE: {adaptive.circuit_breaker_reason} (Paper-trade only)")

    return TradeTicket(
        timestamp=datetime.now(timezone.utc).isoformat(),
        symbol=symbol,
        sector=sector,
        horizon="intraday",
        setup_archetype=archetype,
        action=action,
        direction=direction,
        feasibility_score=feasibility,
        conviction=conviction,
        meta_probability=round(eff_prob, 4),
        expected_r_net=expected_r_net,
        current_price=round(price, 2),
        entry_zone=(entry_lo, entry_hi),
        stop_loss=stop_loss,
        target_1=target_1,
        target_2=target_2,
        risk_reward_t1=rr_t1,
        risk_reward_t2=rr_t2,
        time_stop="Exit 15 min before market close (no overnight carry)",
        kelly_fraction_used=raw_kelly,
        suggested_position_pct=pos_pct,
        suggested_quantity=suggested_qty,
        capital_required=capital_required,
        max_loss_amount=max_loss_amount,
        factor_scores=factor_scores,
        reasons=reasons,
        invalidation_rules=invalidation_rules,
        risks=risks,
        news_sentiment=round(news_sent, 4),
        catalysts=catalysts,
    )
