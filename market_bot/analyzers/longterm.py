"""Institutional Long-Term Trend, Relative Strength & Base-Breakout Trade-Ticket Engine."""

from __future__ import annotations

from datetime import datetime, timezone
import numpy as np
import pandas as pd

from market_bot.config import BotConfig
from market_bot.indicators import (
    atr,
    compute_daily_features,
    fractional_kelly_fraction,
    max_drawdown,
    sma,
)
from market_bot.models import AdaptiveParameters, MarketRegime, NewsSummary, TradeTicket


DEFAULT_LONGTERM_WEIGHTS: dict[str, float] = {
    "trend_template": 0.24,
    "momentum_12_1": 0.20,
    "relative_strength": 0.22,
    "base_vcp_quality": 0.14,
    "risk_stability": 0.12,
    "news_catalyst": 0.08,
}


def _clip(v: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return float(max(lo, min(hi, v)))


def analyze_longterm_symbol(
    symbol: str,
    sector: str,
    daily_df: pd.DataFrame,
    benchmark_df: pd.DataFrame | None,
    regime: MarketRegime,
    config: BotConfig,
    adaptive: AdaptiveParameters,
    meta_probability: float,
    capital: float,
    news: NewsSummary | None = None,
) -> TradeTicket | None:
    """Prepare a complete long-term position ticket using Stage-2 Trend Template, RS, VCP & Fractional Kelly."""
    if daily_df is None or len(daily_df) < 120:
        return None

    df = daily_df.sort_index().copy()
    feats = compute_daily_features(df, benchmark_df)
    last = feats.iloc[-1]

    close = df["close"]
    price = float(close.iloc[-1])
    if price <= 0:
        return None

    sma20 = float(sma(close, 20).iloc[-1])
    sma50 = float(sma(close, 50).iloc[-1])
    sma150 = float(sma(close, 150).iloc[-1])
    sma200 = float(sma(close, 200).iloc[-1])
    atr14 = float(atr(df, 14).iloc[-1])
    eff_atr = max(atr14, price * 0.01)
    mdd_2y = max_drawdown(close.tail(504))
    ann_vol = float(last["ann_vol20"]) * 100.0

    # Minervini-style Stage-2 Trend Template checks (count 0..6)
    template_checks = [
        price > sma50,
        price > sma150,
        price > sma200,
        sma50 > sma200,
        float(last["sma200_slope_20d"]) > 0.0,
        float(last["dist_52w_high"]) >= -0.22,
    ]
    template_hits = sum(1 for ok in template_checks if ok)
    trend_score = _clip((template_hits - 3.0) / 3.0)

    # Multi-horizon momentum (12-1 skip-month + 60d confirmation)
    mom_raw = 0.65 * float(last["mom_12_1"]) + 0.35 * float(last["ret_60d"])
    mom_score = _clip(np.tanh(mom_raw * 3.0))

    # Relative strength vs benchmark
    rs_raw = 0.55 * float(last["rs_60d"]) + 0.45 * float(last["rs_20d"])
    rs_score = _clip(np.tanh(rs_raw * 6.0))

    # Base tightness / VCP & healthy pullback positioning
    vcp_ratio = float(last["vcp_contraction"])
    dist_52w = float(last["dist_52w_high"])
    dist_sma20 = float(last["dist_sma20"])
    if template_hits >= 4 and vcp_ratio <= 0.68 and dist_52w >= -0.10:
        base_score = 0.85  # tight VCP base near highs
    elif template_hits >= 4 and -0.04 <= dist_sma20 <= 0.04:
        base_score = 0.65  # constructive pullback to 20DMA
    elif dist_sma20 > 0.14:
        base_score = -0.35  # extended far above moving averages — wait for pullback
    elif template_hits <= 2:
        base_score = -0.50
    else:
        base_score = 0.15

    # Risk stability (rewards lower realized vol & manageable historical drawdown)
    vol_pen = max(0.0, (ann_vol - 25.0) / 35.0)
    dd_pen = max(0.0, (abs(mdd_2y) - 25.0) / 40.0)
    risk_score = _clip(0.8 - 0.6 * vol_pen - 0.4 * dd_pen)

    news_sent = news.avg_sentiment if news else 0.0
    catalysts = news.catalysts if news else []

    factor_scores = {
        "trend_template": round(trend_score, 4),
        "momentum_12_1": round(mom_score, 4),
        "relative_strength": round(rs_score, 4),
        "base_vcp_quality": round(base_score, 4),
        "risk_stability": round(risk_score, 4),
        "news_catalyst": round(news_sent, 4),
    }

    weights = adaptive.longterm_weights or DEFAULT_LONGTERM_WEIGHTS
    composite = sum(factor_scores[k] * weights.get(k, 0.0) for k in factor_scores)

    # Sector rank lookup
    sec_status = "NEUTRAL"
    for s in regime.sector_rankings:
        if s.sector == sector:
            sec_status = s.trend_status
            break

    # Direction & institutional archetype
    if composite >= 0.20 and template_hits >= 4:
        direction = "LONG"
        if vcp_ratio <= 0.68 and dist_52w >= -0.08:
            archetype = "VCP_BASE_BREAKOUT_ACCUMULATE"
        elif -0.04 <= dist_sma20 <= 0.045:
            archetype = "STAGE2_PULLBACK_ACCUMULATE"
        else:
            archetype = "RELATIVE_STRENGTH_LEADER"
    elif composite <= -0.25 and template_hits <= 2:
        direction = "NEUTRAL"  # Long-term cash equity book avoids downtrends rather than shorting delivery
        archetype = "STAGE4_DOWNTREND_AVOID"
    else:
        direction = "NEUTRAL"
        archetype = "CONSOLIDATION_MONITOR"

    # Key Levels (MAE-calibrated stop-loss + multi-week targets)
    stop_mult = max(1.4, min(3.2, adaptive.longterm_atr_stop_mult))
    swing_low_20 = float(df["low"].tail(20).min())
    atr_stop = price - stop_mult * eff_atr
    structural_stop = max(swing_low_20 - 0.35 * eff_atr, sma200 * 0.985 if price > sma200 else atr_stop)
    # Cap max stop distance at 11% so position risk stays disciplined
    stop_loss = round(max(price * 0.89, min(price - 1.35 * eff_atr, max(atr_stop, structural_stop))), 2)
    risk_unit = max(price - stop_loss, eff_atr)

    entry_lo = round(max(stop_loss + 0.35 * risk_unit, price - 0.55 * eff_atr), 2)
    entry_hi = round(price + 0.45 * eff_atr, 2)
    target_1 = round(price + 2.0 * risk_unit, 2)
    target_2 = round(price + 3.5 * risk_unit, 2)

    rr_t1 = round((target_1 - price) / max(risk_unit, 1e-6), 2)
    rr_t2 = round((target_2 - price) / max(risk_unit, 1e-6), 2)

    total_cost_bps = config.profile.cost_model.delivery_roundtrip_bps + config.profile.cost_model.slippage_bps
    cost_in_r = (price * (total_cost_bps / 10_000.0)) / max(risk_unit, 1e-6)

    eff_prob = float(max(0.25, min(0.84, meta_probability)))
    blended_payoff = 0.45 * rr_t1 + 0.55 * rr_t2
    expected_r_net = round((eff_prob * blended_payoff) - ((1.0 - eff_prob) * 1.0) - cost_in_r, 3)

    # --- Strict Feasibility Gate (0–100) ---
    avg_daily_turnover = float((df["close"] * df["volume"]).tail(20).mean())
    liq_pts = 25.0 if avg_daily_turnover >= 50_000_000 else (18.0 if avg_daily_turnover >= 10_000_000 else 8.0)
    struct_pts = 25.0 if template_hits >= 5 else (18.0 if template_hits == 4 else 6.0)
    cost_pts = 15.0 if cost_in_r <= 0.08 else 8.0
    sec_pts = 15.0 if sec_status in ("LEADING", "IMPROVING") else (9.0 if sec_status == "WEAKENING" else 4.0)
    ext_pts = 10.0 if dist_sma20 <= 0.11 else 3.0
    rr_pts = 10.0 if rr_t2 >= 2.2 else 4.0
    feasibility = round(min(100.0, liq_pts + struct_pts + cost_pts + sec_pts + ext_pts + rr_pts), 1)

    conviction = round(
        max(0.0, min(100.0, 48.0 + composite * 48.0 + (eff_prob - 0.5) * 42.0 + (feasibility - 70.0) * 0.25)),
        1,
    )

    # Fractional Kelly sizing capped by risk & regime exposure
    kelly_scale = adaptive.kelly_scale * (0.5 if adaptive.circuit_breaker_active else 1.0)
    regime_mult = regime.risk_exposure_cap_pct / 100.0
    max_risk_frac = (config.risk.max_risk_per_trade_pct / 100.0) * regime_mult
    raw_kelly, capped_risk_frac = fractional_kelly_fraction(
        win_prob=eff_prob,
        payoff_ratio=blended_payoff,
        kelly_scale=kelly_scale,
        max_risk_fraction=max_risk_frac,
    )
    if direction != "LONG" or expected_r_net <= 0.10:
        capped_risk_frac = 0.0
        raw_kelly = 0.0

    risk_budget = capital * capped_risk_frac
    qty_by_risk = int(risk_budget // max(risk_unit, 1e-6)) if risk_budget > 0 else 0
    max_pos_capital = capital * (config.risk.max_single_position_pct / 100.0) * regime_mult
    qty_by_cap = int(max_pos_capital // price)
    suggested_qty = max(0, min(qty_by_risk, qty_by_cap))
    capital_required = round(suggested_qty * price, 2)
    max_loss_amount = round(suggested_qty * risk_unit, 2)
    pos_pct = round((capital_required / max(capital, 1.0)) * 100.0, 2)

    if (
        direction == "LONG"
        and feasibility >= adaptive.min_feasibility_gate
        and expected_r_net >= 0.20
        and conviction >= 62.0
        and not adaptive.circuit_breaker_active
    ):
        action = "READY_LONG"
    elif direction == "LONG" and feasibility >= 60.0:
        action = "WATCHLIST"
    elif archetype == "STAGE4_DOWNTREND_AVOID":
        action = "AVOID"
    else:
        action = "WATCHLIST"

    reasons = [
        f"Stage-2 Trend Template: {template_hits}/6 checks passed (SMA50={sma50:.2f}, SMA200={sma200:.2f})",
        f"Momentum 12-1M={float(last['mom_12_1'])*100:+.1f}% | 60D RS vs Benchmark={float(last['rs_60d'])*100:+.1f}% | Sector: {sec_status}",
        f"Base VCP contraction={vcp_ratio:.2f} | Dist to 52W High={dist_52w*100:+.1f}% | Net Expected R={expected_r_net:+.2f}R",
    ]
    if catalysts:
        reasons.append(f"News catalysts: {', '.join(catalysts)} (sentiment {news_sent:+.2f})")

    invalidation_rules = [
        f"Accumulate strictly inside [{entry_lo:.2f}, {entry_hi:.2f}]; do not chase > 5% above entry band",
        f"Hard structural exit on daily close below {stop_loss:.2f} (1R = {risk_unit:.2f})",
        f"Book 40–50% at Target 1 ({target_1:.2f}) and trail remainder with 20DMA / 2x ATR",
        "Review or exit at 60 trading days if net gain < +0.5R (capital velocity rule)",
    ]

    risks: list[str] = []
    if dist_sma20 > 0.10:
        risks.append(f"Stretched {dist_sma20*100:.1f}% above 20DMA — stagger entry or await pullback")
    if ann_vol > 32.0:
        risks.append(f"Elevated annualized volatility ({ann_vol:.1f}%) — position size capped")
    if regime.benchmark_trend == "BEARISH":
        risks.append("Broad market benchmark is BEARISH — keep allocation within 40% exposure cap")
    if adaptive.circuit_breaker_active:
        risks.append(f"CIRCUIT BREAKER ACTIVE: {adaptive.circuit_breaker_reason} (Paper-trade only)")

    return TradeTicket(
        timestamp=datetime.now(timezone.utc).isoformat(),
        symbol=symbol,
        sector=sector,
        horizon="longterm",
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
        time_stop="3–12 months (vertical review at 60 trading days if flat)",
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
