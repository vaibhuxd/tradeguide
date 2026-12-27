"""Vectorized institutional indicators, microstructure signals, and Triple-Barrier labeling."""

from __future__ import annotations

import numpy as np
import pandas as pd


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=max(1, window // 2)).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    return out.fillna(50.0)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high = df["high"]
    low = df["low"]
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean()


def bollinger_bands(
    close: pd.Series, window: int = 20, num_std: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    mid = close.rolling(window=window, min_periods=max(2, window // 2)).mean()
    std = close.rolling(window=window, min_periods=max(2, window // 2)).std().fillna(0.0)
    upper = mid + num_std * std
    lower = mid - num_std * std
    width_pct = ((upper - lower) / mid.replace(0.0, np.nan)).fillna(0.0) * 100.0
    return lower, mid, upper, width_pct


def session_vwap_bands(intraday_df: pd.DataFrame) -> pd.DataFrame:
    """Compute Auction Market Theory session VWAP and ±1σ / ±2σ institutional value bands."""
    typical = (intraday_df["high"] + intraday_df["low"] + intraday_df["close"]) / 3.0
    vol = intraday_df["volume"].clip(lower=0.0)
    dates = intraday_df.index.date

    pv = typical * vol
    cum_pv = pv.groupby(dates).cumsum()
    cum_vol = vol.groupby(dates).cumsum()
    vwap = (cum_pv / cum_vol.replace(0.0, np.nan)).fillna(typical)

    # Volume-weighted rolling variance around session VWAP
    sq_dev = ((typical - vwap) ** 2) * vol
    cum_sq_dev = sq_dev.groupby(dates).cumsum()
    var = (cum_sq_dev / cum_vol.replace(0.0, np.nan)).fillna(0.0).clip(lower=0.0)
    std = np.sqrt(var)
    # Fallback floor so z-score stays well-behaved on early session bars
    fallback_std = (intraday_df["high"] - intraday_df["low"]).rolling(10, min_periods=1).mean().fillna(0.0) * 0.5
    eff_std = np.maximum(std, fallback_std.replace(0.0, np.nan).fillna(1e-6))

    zscore = ((intraday_df["close"] - vwap) / eff_std).replace([np.inf, -np.inf], 0.0).fillna(0.0)
    return pd.DataFrame(
        {
            "vwap": vwap,
            "vwap_std": eff_std,
            "vwap_upper_1": vwap + eff_std,
            "vwap_lower_1": vwap - eff_std,
            "vwap_upper_2": vwap + 2.0 * eff_std,
            "vwap_lower_2": vwap - 2.0 * eff_std,
            "vwap_z": zscore.clip(-4.0, 4.0),
        },
        index=intraday_df.index,
    )


def detect_liquidity_sweep(df: pd.DataFrame, lookback: int = 12) -> tuple[str, float]:
    """Detect institutional stop-run / liquidity sweep on recent bars.

    Bullish sweep: bar wicks below prior `lookback` swing low, closes back above that swing low
    with strong lower-wick rejection and elevated volume (absorption).
    Bearish sweep: bar wicks above prior `lookback` swing high, closes back below it.
    Returns (sweep_type, strength_0_to_1).
    """
    if len(df) < lookback + 3:
        return "NONE", 0.0

    recent = df.iloc[-3:]
    avg_vol = float(df["volume"].iloc[-(lookback + 3) : -3].mean() or 1.0)
    prior_window = df.iloc[-(lookback + 3) : -3]
    swing_low = float(prior_window["low"].min())
    swing_high = float(prior_window["high"].max())

    best_type = "NONE"
    best_strength = 0.0

    for _, bar in recent.iterrows():
        bar_range = max(float(bar["high"] - bar["low"]), 1e-6)
        vol_ratio = float(bar["volume"]) / max(avg_vol, 1.0)
        # Bullish liquidity sweep (sell-side stop hunt & absorption)
        if float(bar["low"]) < swing_low and float(bar["close"]) > swing_low:
            lower_wick = min(float(bar["open"]), float(bar["close"])) - float(bar["low"])
            wick_ratio = lower_wick / bar_range
            strength = min(1.0, 0.45 * min(1.0, wick_ratio * 1.5) + 0.55 * min(1.0, vol_ratio / 1.8))
            if strength > best_strength:
                best_type = "BULLISH_SWEEP"
                best_strength = strength
        # Bearish liquidity sweep (buy-side stop hunt & distribution)
        elif float(bar["high"]) > swing_high and float(bar["close"]) < swing_high:
            upper_wick = float(bar["high"]) - max(float(bar["open"]), float(bar["close"]))
            wick_ratio = upper_wick / bar_range
            strength = min(1.0, 0.45 * min(1.0, wick_ratio * 1.5) + 0.55 * min(1.0, vol_ratio / 1.8))
            if strength > best_strength:
                best_type = "BEARISH_SWEEP"
                best_strength = strength

    return best_type, round(best_strength, 3)


def relative_volume(volume: pd.Series, window: int = 20) -> pd.Series:
    avg_vol = volume.rolling(window=window, min_periods=5).mean()
    return (volume / avg_vol.replace(0.0, np.nan)).fillna(1.0)


def annualized_volatility(close: pd.Series, window: int = 20) -> pd.Series:
    returns = close.pct_change()
    return returns.rolling(window=window, min_periods=5).std().fillna(0.0) * np.sqrt(252.0)


def max_drawdown(close: pd.Series) -> float:
    if close.empty:
        return 0.0
    running_max = close.cummax()
    dd = (close / running_max.replace(0.0, np.nan)) - 1.0
    return float(dd.min()) * 100.0


def fractional_kelly_fraction(
    win_prob: float,
    payoff_ratio: float,
    kelly_scale: float = 0.35,
    max_risk_fraction: float = 0.01,
) -> tuple[float, float]:
    """Compute Fractional Kelly risk fraction capped strictly by risk-of-ruin guardrails.

    Returns (raw_fractional_kelly, capped_risk_fraction_of_capital).
    """
    p = max(0.01, min(0.99, win_prob))
    b = max(0.5, payoff_ratio)
    full_kelly = p - ((1.0 - p) / b)
    if full_kelly <= 0.0:
        return 0.0, 0.0
    frac = full_kelly * kelly_scale
    capped = min(frac, max_risk_fraction)
    return round(frac, 4), round(capped, 5)


def triple_barrier_labels(
    df: pd.DataFrame,
    horizon_bars: int = 10,
    pt_atr_mult: float = 2.0,
    sl_atr_mult: float = 1.25,
    atr_period: int = 14,
) -> pd.DataFrame:
    """Marcos López de Prado path-dependent Triple-Barrier labeling (long-side primary outcomes).

    For each bar t:
      - Upper barrier = close[t] + pt_atr_mult * atr[t]
      - Lower barrier = close[t] - sl_atr_mult * atr[t]
      - Vertical barrier = t + horizon_bars
    Returns DataFrame with columns: label (1=win/PT, 0=loss/SL/neg-timeout), realized_r, exit_idx_offset, mae_r, mfe_r.
    """
    n = len(df)
    atr_vals = atr(df, atr_period).to_numpy(dtype=float)
    closes = df["close"].to_numpy(dtype=float)
    highs = df["high"].to_numpy(dtype=float)
    lows = df["low"].to_numpy(dtype=float)

    labels = np.full(n, np.nan)
    realized_r = np.full(n, np.nan)
    exit_offsets = np.full(n, np.nan)
    mae_r_arr = np.full(n, np.nan)
    mfe_r_arr = np.full(n, np.nan)

    for i in range(atr_period, n - horizon_bars):
        entry = closes[i]
        risk = max(sl_atr_mult * atr_vals[i], entry * 0.003)
        upper = entry + pt_atr_mult * atr_vals[i]
        lower = entry - risk

        outcome = np.nan
        r_val = 0.0
        end_offset = horizon_bars
        max_fav = 0.0
        max_adv = 0.0

        for step in range(1, horizon_bars + 1):
            hi = highs[i + step]
            lo = lows[i + step]
            max_fav = max(max_fav, (hi - entry) / risk)
            max_adv = max(max_adv, (entry - lo) / risk)

            hit_sl = lo <= lower
            hit_pt = hi >= upper
            if hit_sl and hit_pt:
                # Conservative tie-break: assume adverse stop hit first on ambiguous bar
                outcome = 0.0
                r_val = -1.0
                end_offset = step
                break
            if hit_sl:
                outcome = 0.0
                r_val = -1.0
                end_offset = step
                break
            if hit_pt:
                outcome = 1.0
                r_val = (upper - entry) / risk
                end_offset = step
                break

        if np.isnan(outcome):
            # Vertical time barrier reached
            final_c = closes[i + horizon_bars]
            r_val = (final_c - entry) / risk
            outcome = 1.0 if r_val > 0.15 else 0.0

        labels[i] = outcome
        realized_r[i] = r_val
        exit_offsets[i] = end_offset
        mae_r_arr[i] = max_adv
        mfe_r_arr[i] = max_fav

    return pd.DataFrame(
        {
            "label": labels,
            "realized_r": realized_r,
            "exit_offset": exit_offsets,
            "mae_r": mae_r_arr,
            "mfe_r": mfe_r_arr,
        },
        index=df.index,
    )


def compute_daily_features(
    df: pd.DataFrame, benchmark_df: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Strictly causal daily quantitative & structure features for scoring and Purged Meta-Labeling."""
    out = pd.DataFrame(index=df.index)
    close = df["close"]
    volume = df["volume"]

    sma20 = sma(close, 20)
    sma50 = sma(close, 50)
    sma150 = sma(close, 150)
    sma200 = sma(close, 200)
    atr14 = atr(df, 14)
    _, _, _, bb_width = bollinger_bands(close, 20, 2.0)

    out["ret_1d"] = close.pct_change(1).fillna(0.0)
    out["ret_5d"] = close.pct_change(5).fillna(0.0)
    out["ret_20d"] = close.pct_change(20).fillna(0.0)
    out["ret_60d"] = close.pct_change(60).fillna(0.0)
    out["mom_12_1"] = (close.shift(21) / close.shift(252) - 1.0).fillna(out["ret_60d"])
    out["dist_sma20"] = ((close / sma20.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["dist_sma50"] = ((close / sma50.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["dist_sma150"] = ((close / sma150.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["dist_sma200"] = ((close / sma200.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["sma50_vs_200"] = ((sma50 / sma200.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["sma200_slope_20d"] = (sma200 / sma200.shift(20).replace(0.0, np.nan) - 1.0).fillna(0.0)
    out["rsi14"] = (rsi(close, 14) - 50.0) / 50.0
    out["atr_pct"] = (atr14 / close.replace(0.0, np.nan)).fillna(0.0)
    out["rvol20"] = np.log1p(relative_volume(volume, 20).clip(0.0, 10.0))
    out["bb_squeeze"] = bb_width.rolling(120, min_periods=20).rank(pct=True).fillna(0.5)
    high_252 = close.rolling(252, min_periods=30).max()
    low_252 = close.rolling(252, min_periods=30).min()
    out["dist_52w_high"] = ((close / high_252.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["dist_52w_low"] = ((close / low_252.replace(0.0, np.nan)) - 1.0).fillna(0.0)
    out["ann_vol20"] = annualized_volatility(close, 20)

    # Volatility Contraction (VCP) ratio: recent 10d range vs prior 40d range (< 0.65 = tightening base)
    recent_range = (df["high"].rolling(10).max() - df["low"].rolling(10).min()) / close.replace(0.0, np.nan)
    prior_range = (df["high"].rolling(40).max() - df["low"].rolling(40).min()) / close.replace(0.0, np.nan)
    out["vcp_contraction"] = (recent_range / prior_range.replace(0.0, np.nan)).fillna(1.0).clip(0.1, 2.0)

    if benchmark_df is not None and not benchmark_df.empty:
        bench_close = benchmark_df["close"].reindex(df.index).ffill()
        bench_ret20 = bench_close.pct_change(20).fillna(0.0)
        bench_ret60 = bench_close.pct_change(60).fillna(0.0)
        out["rs_20d"] = out["ret_20d"] - bench_ret20
        out["rs_60d"] = out["ret_60d"] - bench_ret60
    else:
        out["rs_20d"] = 0.0
        out["rs_60d"] = 0.0

    return out.replace([np.inf, -np.inf], 0.0).fillna(0.0)
