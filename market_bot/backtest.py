"""Cost-aware walk-forward historical backtester with MAE/MFE, Expectancy, and Benchmark comparison."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from market_bot.config import BotConfig
from market_bot.indicators import atr, compute_daily_features, max_drawdown, sma
from market_bot.models import BacktestSummary


@dataclass
class _OpenPosition:
    symbol: str
    entry_date: pd.Timestamp
    entry_price: float
    stop_loss: float
    target_1: float
    target_2: float
    risk_unit: float
    qty: int
    initial_qty: int
    bars_held: int = 0
    t1_booked: bool = False
    max_fav_price: float = 0.0
    max_adv_price: float = 0.0


def run_walkforward_backtest(
    config: BotConfig,
    daily_data: dict[str, pd.DataFrame],
    benchmark_df: pd.DataFrame | None,
    horizon: str = "longterm",
    initial_capital: float | None = None,
) -> BacktestSummary:
    """Simulate strictly causal trade-ticket rules net of brokerage, STT/taxes, and slippage."""
    capital = float(initial_capital or config.risk.default_capital)
    cash = capital

    tradable = {
        sym: df.sort_index().copy()
        for sym, df in daily_data.items()
        if not sym.startswith("^") and len(df) >= 160
    }
    if not tradable:
        raise ValueError("Not enough historical daily bars (>=160) across symbols to run backtest.")

    # Precompute causal features and ATR per symbol
    feat_map: dict[str, pd.DataFrame] = {}
    atr_map: dict[str, pd.Series] = {}
    sma50_map: dict[str, pd.Series] = {}
    sma200_map: dict[str, pd.Series] = {}
    for sym, df in tradable.items():
        feat_map[sym] = compute_daily_features(df, benchmark_df)
        atr_map[sym] = atr(df, 14)
        sma50_map[sym] = sma(df["close"], 50)
        sma200_map[sym] = sma(df["close"], 200)

    # Unified trading calendar after 140-bar indicator warmup
    all_dates = sorted({dt for df in tradable.values() for dt in df.index})
    if len(all_dates) <= 150:
        raise ValueError("Insufficient date span for walk-forward backtest.")
    sim_dates = all_dates[140:]

    is_short = horizon == "intraday"
    roundtrip_bps = (
        config.profile.cost_model.intraday_roundtrip_bps
        if is_short
        else config.profile.cost_model.delivery_roundtrip_bps
    )
    one_way_cost_rate = (roundtrip_bps * 0.5 + config.profile.cost_model.slippage_bps) / 10_000.0
    max_positions = 5 if is_short else 7
    max_hold_bars = 4 if is_short else 45
    stop_mult = 1.4 if is_short else 2.0
    t1_mult = 1.5 if is_short else 2.0
    t2_mult = 2.5 if is_short else 3.5

    open_positions: dict[str, _OpenPosition] = {}
    trade_rs: list[float] = []
    trade_pnls: list[float] = []
    winner_maes: list[float] = []
    all_mfes: list[float] = []
    total_costs = 0.0
    equity_curve: list[dict[str, Any]] = []

    for dt in sim_dates:
        # 1. Manage open positions on current bar
        to_close: list[str] = []
        for sym, pos in open_positions.items():
            df = tradable[sym]
            if dt not in df.index:
                continue
            bar = df.loc[dt]
            hi = float(bar["high"])
            lo = float(bar["low"])
            cl = float(bar["close"])
            pos.bars_held += 1
            pos.max_fav_price = max(pos.max_fav_price, hi)
            pos.max_adv_price = min(pos.max_adv_price, lo)

            # Stop-loss check first (conservative ordering)
            if lo <= pos.stop_loss:
                fill = pos.stop_loss * (1.0 - one_way_cost_rate)
                cost = pos.stop_loss * one_way_cost_rate * pos.qty
                total_costs += cost
                proceeds = fill * pos.qty
                cash += proceeds
                if pos.t1_booked:
                    sold_t1 = pos.initial_qty - pos.qty
                    t1_fill = pos.target_1 * (1.0 - one_way_cost_rate)
                    pnl = (t1_fill - pos.entry_price) * sold_t1 + (fill - pos.entry_price) * pos.qty
                    avg_exit = (t1_fill * sold_t1 + fill * pos.qty) / max(1, pos.initial_qty)
                    r_val = (avg_exit - pos.entry_price) / max(pos.risk_unit, 1e-6)
                else:
                    pnl = (fill - pos.entry_price) * pos.qty
                    r_val = (fill - pos.entry_price) / max(pos.risk_unit, 1e-6)
                trade_pnls.append(pnl)
                trade_rs.append(r_val)
                mae_r = max(0.0, (pos.entry_price - pos.max_adv_price) / max(pos.risk_unit, 1e-6))
                mfe_r = max(0.0, (pos.max_fav_price - pos.entry_price) / max(pos.risk_unit, 1e-6))
                all_mfes.append(mfe_r)
                if r_val > 0:
                    winner_maes.append(mae_r)
                to_close.append(sym)
                continue

            # Partial exit at Target 1 + shift stop to breakeven
            if not pos.t1_booked and hi >= pos.target_1 and pos.qty >= 2:
                half_qty = pos.qty // 2
                fill = pos.target_1 * (1.0 - one_way_cost_rate)
                cost = pos.target_1 * one_way_cost_rate * half_qty
                total_costs += cost
                cash += fill * half_qty
                pos.qty -= half_qty
                pos.t1_booked = True
                pos.stop_loss = max(pos.stop_loss, pos.entry_price * 1.001)

            # Full exit at Target 2 or Vertical Time Stop
            if hi >= pos.target_2 or pos.bars_held >= max_hold_bars:
                raw_exit = pos.target_2 if hi >= pos.target_2 else cl
                fill = raw_exit * (1.0 - one_way_cost_rate)
                cost = raw_exit * one_way_cost_rate * pos.qty
                total_costs += cost
                cash += fill * pos.qty
                # Blended realized PnL accounting for partial T1 booking
                if pos.t1_booked:
                    sold_t1 = pos.initial_qty - pos.qty
                    pnl = (pos.target_1 * (1.0 - one_way_cost_rate) - pos.entry_price) * sold_t1 + (
                        fill - pos.entry_price
                    ) * pos.qty
                    avg_exit = (
                        pos.target_1 * sold_t1 + fill * pos.qty
                    ) / max(1, pos.initial_qty)
                    r_val = (avg_exit - pos.entry_price) / max(pos.risk_unit, 1e-6)
                else:
                    pnl = (fill - pos.entry_price) * pos.qty
                    r_val = (fill - pos.entry_price) / max(pos.risk_unit, 1e-6)
                trade_pnls.append(pnl)
                trade_rs.append(r_val)
                mae_r = max(0.0, (pos.entry_price - pos.max_adv_price) / max(pos.risk_unit, 1e-6))
                mfe_r = max(0.0, (pos.max_fav_price - pos.entry_price) / max(pos.risk_unit, 1e-6))
                all_mfes.append(mfe_r)
                if r_val > 0:
                    winner_maes.append(mae_r)
                to_close.append(sym)

        for sym in to_close:
            open_positions.pop(sym, None)

        # 2. Mark-to-market current portfolio equity
        mtm_val = cash
        for sym, pos in open_positions.items():
            df = tradable[sym]
            last_c = float(df.loc[:dt, "close"].iloc[-1])
            mtm_val += last_c * pos.qty

        # 3. Evaluate new causal entries if slots & benchmark filter allow
        bench_ok = True
        if benchmark_df is not None and dt in benchmark_df.index:
            b_slice = benchmark_df.loc[:dt, "close"]
            if len(b_slice) >= 50:
                b_now = float(b_slice.iloc[-1])
                b_sma50 = float(b_slice.tail(50).mean())
                b_sma200 = float(b_slice.tail(min(200, len(b_slice))).mean())
                bench_ok = (b_now > b_sma200) or (b_now > b_sma50)

        if bench_ok and len(open_positions) < max_positions:
            candidates: list[tuple[float, str, float, float]] = []
            for sym, df in tradable.items():
                if sym in open_positions or dt not in df.index:
                    continue
                row = feat_map[sym].loc[dt]
                price = float(df.loc[dt, "close"])
                a14 = float(atr_map[sym].loc[dt])
                s50 = float(sma50_map[sym].loc[dt])
                s200 = float(sma200_map[sym].loc[dt])
                if price <= 0 or a14 <= 0 or np.isnan(s50) or np.isnan(s200):
                    continue

                if is_short:
                    # Short-term momentum/breakout setup
                    if (
                        price > s50
                        and float(row["rs_20d"]) > 0.015
                        and float(row["ret_1d"]) > 0.005
                        and float(row["rvol20"]) > np.log1p(1.05)
                        and -0.10 <= float(row["rsi14"]) <= 0.45
                    ):
                        score = float(row["rs_20d"]) * 4.0 + float(row["rvol20"]) * 0.6 + float(row["ret_5d"])
                        candidates.append((score, sym, price, a14))
                else:
                    # Stage-2 Trend + Relative Strength + Controlled Volatility setup
                    if (
                        price > s50 > s200
                        and float(row["sma200_slope_20d"]) > 0.0
                        and float(row["rs_60d"]) > 0.02
                        and float(row["dist_52w_high"]) >= -0.15
                        and float(row["dist_sma20"]) <= 0.09
                    ):
                        score = (
                            float(row["rs_60d"]) * 3.0
                            + float(row["mom_12_1"]) * 1.5
                            + (1.0 - float(row["vcp_contraction"])) * 0.8
                        )
                        candidates.append((score, sym, price, a14))

            candidates.sort(key=lambda x: x[0], reverse=True)
            for _, sym, price, a14 in candidates:
                if len(open_positions) >= max_positions:
                    break
                fill_entry = price * (1.0 + one_way_cost_rate)
                stop = round(fill_entry - stop_mult * a14, 2)
                risk_unit = max(fill_entry - stop, fill_entry * 0.01)
                risk_budget = mtm_val * (config.risk.max_risk_per_trade_pct / 100.0)
                max_pos_val = min(cash * 0.98, mtm_val * (config.risk.max_single_position_pct / 100.0))
                qty = int(min(risk_budget // risk_unit, max_pos_val // fill_entry))
                if qty <= 0:
                    continue
                notional = fill_entry * qty
                if notional > cash:
                    continue
                total_costs += price * one_way_cost_rate * qty
                cash -= notional
                open_positions[sym] = _OpenPosition(
                    symbol=sym,
                    entry_date=dt,
                    entry_price=fill_entry,
                    stop_loss=stop,
                    target_1=round(fill_entry + t1_mult * risk_unit, 2),
                    target_2=round(fill_entry + t2_mult * risk_unit, 2),
                    risk_unit=risk_unit,
                    qty=qty,
                    initial_qty=qty,
                    max_fav_price=fill_entry,
                    max_adv_price=fill_entry,
                )

        # Record daily equity point
        mtm_end = cash
        for sym, pos in open_positions.items():
            last_c = float(tradable[sym].loc[:dt, "close"].iloc[-1])
            mtm_end += last_c * pos.qty
        equity_curve.append({"date": dt.strftime("%Y-%m-%d"), "equity": round(mtm_end, 2)})

    # Mark-to-market closeout of remaining open positions for consistent trade statistics
    final_dt = sim_dates[-1]
    for sym, pos in list(open_positions.items()):
        last_c = float(tradable[sym].loc[:final_dt, "close"].iloc[-1])
        fill = last_c * (1.0 - one_way_cost_rate)
        if pos.t1_booked:
            sold_t1 = pos.initial_qty - pos.qty
            t1_fill = pos.target_1 * (1.0 - one_way_cost_rate)
            pnl = (t1_fill - pos.entry_price) * sold_t1 + (fill - pos.entry_price) * pos.qty
            avg_exit = (t1_fill * sold_t1 + fill * pos.qty) / max(1, pos.initial_qty)
            r_val = (avg_exit - pos.entry_price) / max(pos.risk_unit, 1e-6)
        else:
            pnl = (fill - pos.entry_price) * pos.qty
            r_val = (fill - pos.entry_price) / max(pos.risk_unit, 1e-6)
        trade_pnls.append(pnl)
        trade_rs.append(r_val)
        mae_r = max(0.0, (pos.entry_price - pos.max_adv_price) / max(pos.risk_unit, 1e-6))
        mfe_r = max(0.0, (pos.max_fav_price - pos.entry_price) / max(pos.risk_unit, 1e-6))
        all_mfes.append(mfe_r)
        if r_val > 0:
            winner_maes.append(mae_r)

    # Compute summary metrics
    eq_series = pd.Series([p["equity"] for p in equity_curve], dtype=float)
    final_cap = float(eq_series.iloc[-1]) if not eq_series.empty else capital
    total_ret_pct = ((final_cap / capital) - 1.0) * 100.0
    n_days = max(1, len(eq_series))
    years = n_days / 252.0
    cagr = (((final_cap / capital) ** (1.0 / max(years, 0.1))) - 1.0) * 100.0 if final_cap > 0 else -100.0

    daily_rets = eq_series.pct_change().dropna()
    sharpe = (
        float((daily_rets.mean() / daily_rets.std()) * np.sqrt(252.0))
        if len(daily_rets) > 10 and daily_rets.std() > 1e-9
        else 0.0
    )
    mdd = max_drawdown(eq_series)

    # Benchmark return over exact same date span
    bench_ret = 0.0
    if benchmark_df is not None and not benchmark_df.empty:
        b_span = benchmark_df.loc[(benchmark_df.index >= sim_dates[0]) & (benchmark_df.index <= sim_dates[-1]), "close"]
        if len(b_span) >= 2:
            bench_ret = ((float(b_span.iloc[-1]) / float(b_span.iloc[0])) - 1.0) * 100.0

    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p <= 0]
    win_rate = (len(wins) / max(1, len(trade_pnls))) * 100.0 if trade_pnls else 0.0
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (2.0 if gross_profit > 0 else 0.0)
    expectancy_r = float(np.mean(trade_rs)) if trade_rs else 0.0
    avg_win_mae = float(np.mean(winner_maes)) if winner_maes else 0.0
    avg_mfe = float(np.mean(all_mfes)) if all_mfes else 0.0

    return BacktestSummary(
        profile=config.profile.key,
        horizon=horizon,
        start_date=sim_dates[0].strftime("%Y-%m-%d"),
        end_date=sim_dates[-1].strftime("%Y-%m-%d"),
        initial_capital=round(capital, 2),
        final_capital=round(final_cap, 2),
        total_return_pct=round(total_ret_pct, 2),
        cagr_pct=round(cagr, 2),
        benchmark_return_pct=round(bench_ret, 2),
        sharpe_ratio=round(sharpe, 2),
        max_drawdown_pct=round(mdd, 2),
        win_rate_pct=round(win_rate, 1),
        profit_factor=round(profit_factor, 2),
        expectancy_r=round(expectancy_r, 3),
        avg_winner_mae_r=round(avg_win_mae, 3),
        avg_mfe_r=round(avg_mfe, 3),
        total_trades=len(trade_pnls),
        total_costs_paid=round(total_costs, 2),
        equity_curve=equity_curve[-90:],  # compact recent curve for dashboard/JSON
    )
