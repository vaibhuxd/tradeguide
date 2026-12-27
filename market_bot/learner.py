"""Institutional Daily Learning Engine: Triple-Barrier Meta-Labeling, Purged CV, MAE/MFE Grading & Mistake Correction."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from market_bot.analyzers.intraday import DEFAULT_INTRADAY_WEIGHTS
from market_bot.analyzers.longterm import DEFAULT_LONGTERM_WEIGHTS
from market_bot.indicators import compute_daily_features, triple_barrier_labels
from market_bot.models import AdaptiveParameters, LearningReport, MistakeRecord
from market_bot.storage import MarketMemoryStore


META_FEATURE_COLS = [
    "ret_1d",
    "ret_5d",
    "ret_20d",
    "ret_60d",
    "mom_12_1",
    "dist_sma20",
    "dist_sma50",
    "dist_sma200",
    "sma50_vs_200",
    "sma200_slope_20d",
    "rsi14",
    "atr_pct",
    "rvol20",
    "bb_squeeze",
    "dist_52w_high",
    "ann_vol20",
    "vcp_contraction",
    "rs_20d",
    "rs_60d",
]


def default_adaptive_params() -> AdaptiveParameters:
    return AdaptiveParameters(
        intraday_weights=dict(DEFAULT_INTRADAY_WEIGHTS),
        longterm_weights=dict(DEFAULT_LONGTERM_WEIGHTS),
        intraday_atr_stop_mult=1.40,
        longterm_atr_stop_mult=2.00,
        kelly_scale=0.35,
        min_rvol_gate=1.15,
        min_feasibility_gate=72.0,
        circuit_breaker_active=False,
        circuit_breaker_reason=None,
    )


def compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 8) -> float:
    """Population Stability Index (PSI) to detect concept/feature drift between training & live distributions."""
    if len(expected) < 30 or len(actual) < 15:
        return 0.0
    quantiles = np.linspace(0.0, 1.0, bins + 1)
    edges = np.unique(np.quantile(expected, quantiles))
    if len(edges) < 3:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    exp_counts, _ = np.histogram(expected, bins=edges)
    act_counts, _ = np.histogram(actual, bins=edges)
    exp_pct = np.clip(exp_counts / max(1, exp_counts.sum()), 1e-4, 1.0)
    act_pct = np.clip(act_counts / max(1, act_counts.sum()), 1e-4, 1.0)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


class PurgedMetaModel:
    """Two-stage Meta-Labeling classifier validated strictly via Purged & Embargoed chronological CV."""

    def __init__(self, horizon_bars: int, pt_atr_mult: float, sl_atr_mult: float, embargo_bars: int = 3) -> None:
        self.horizon_bars = horizon_bars
        self.pt_atr_mult = pt_atr_mult
        self.sl_atr_mult = sl_atr_mult
        self.embargo_bars = embargo_bars
        self.model: Pipeline | None = None
        self.cv_auc: float | None = None
        self.cv_brier: float | None = None
        self.drift_psi: float = 0.0
        self.winner_mae_p85: float | None = None
        self.feature_importances: dict[str, float] = {}

    def fit_from_universe(
        self,
        daily_data: dict[str, pd.DataFrame],
        benchmark_df: pd.DataFrame | None,
    ) -> dict[str, float | None]:
        frames: list[pd.DataFrame] = []
        for sym, df in daily_data.items():
            if sym.startswith("^") or len(df) < 140:
                continue
            feats = compute_daily_features(df, benchmark_df)
            tb = triple_barrier_labels(
                df,
                horizon_bars=self.horizon_bars,
                pt_atr_mult=self.pt_atr_mult,
                sl_atr_mult=self.sl_atr_mult,
            )
            joined = feats[META_FEATURE_COLS].copy()
            joined["label"] = tb["label"]
            joined["realized_r"] = tb["realized_r"]
            joined["mae_r"] = tb["mae_r"]
            joined["mfe_r"] = tb["mfe_r"]
            joined["date_ord"] = [ts.toordinal() for ts in joined.index]
            # Meta-labeling filter: keep primary candidate bars (trend/momentum or oversold pullback)
            primary_mask = (joined["dist_sma200"] > -0.05) | (joined["rsi14"] < -0.35)
            cleaned = joined[primary_mask].dropna(subset=["label"])
            if not cleaned.empty:
                frames.append(cleaned)

        if not frames:
            return {"auc": None, "brier": None, "psi": 0.0}

        full = pd.concat(frames, axis=0).sort_values("date_ord")
        if len(full) < 150 or full["label"].nunique() < 2:
            return {"auc": None, "brier": None, "psi": 0.0}

        # Historical winning-trade 85th-percentile MAE (for MAE-informed stop calibration)
        winners = full[full["label"] == 1.0]
        if len(winners) >= 20:
            self.winner_mae_p85 = round(float(np.quantile(winners["mae_r"].to_numpy(), 0.85)), 3)

        X = full[META_FEATURE_COLS].to_numpy(dtype=float)
        y = full["label"].to_numpy(dtype=int)
        unique_dates = np.sort(full["date_ord"].unique())
        date_arr = full["date_ord"].to_numpy()

        # Purged & Embargoed Walk-Forward Cross-Validation (4 chronological folds)
        n_dates = len(unique_dates)
        purge_gap = max(self.horizon_bars + self.embargo_bars, 5)
        n_splits = 4
        fold_size = max(15, n_dates // (n_splits + 2))
        oof_preds: list[float] = []
        oof_true: list[int] = []

        for k in range(1, n_splits + 1):
            val_start_idx = min(n_dates - fold_size, (k + 1) * fold_size)
            val_end_idx = min(n_dates - 1, val_start_idx + fold_size)
            train_end_idx = val_start_idx - purge_gap
            if train_end_idx < 30 or val_end_idx <= val_start_idx:
                continue

            train_cutoff = unique_dates[train_end_idx]
            val_start = unique_dates[val_start_idx]
            val_end = unique_dates[val_end_idx]

            tr_mask = date_arr <= train_cutoff
            va_mask = (date_arr >= val_start) & (date_arr <= val_end)
            if tr_mask.sum() < 80 or va_mask.sum() < 20 or len(np.unique(y[tr_mask])) < 2:
                continue

            # Exponential recency sample weights so recent regimes carry higher weight
            tr_dates = date_arr[tr_mask]
            age_norm = (tr_dates.max() - tr_dates) / max(1.0, (tr_dates.max() - tr_dates.min()))
            sample_w = np.exp(-1.2 * age_norm)

            pipe = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("clf", LogisticRegression(C=0.35, max_iter=500, class_weight="balanced")),
                ]
            )
            pipe.fit(X[tr_mask], y[tr_mask], clf__sample_weight=sample_w)
            probs = pipe.predict_proba(X[va_mask])[:, 1]
            oof_preds.extend(probs.tolist())
            oof_true.extend(y[va_mask].tolist())

        if len(oof_true) >= 40 and len(set(oof_true)) == 2:
            self.cv_auc = round(float(roc_auc_score(oof_true, oof_preds)), 4)
            self.cv_brier = round(float(brier_score_loss(oof_true, oof_preds)), 4)

        # Fit final production meta-model on all purged history (with recency decay)
        age_all = (date_arr.max() - date_arr) / max(1.0, (date_arr.max() - date_arr.min()))
        w_all = np.exp(-1.1 * age_all)
        final_pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=0.35, max_iter=500, class_weight="balanced")),
            ]
        )
        final_pipe.fit(X, y, clf__sample_weight=w_all)
        self.model = final_pipe

        coefs = final_pipe.named_steps["clf"].coef_[0]
        self.feature_importances = {
            col: round(float(c), 4) for col, c in zip(META_FEATURE_COLS, coefs)
        }

        # Concept drift check (PSI on recent 25 unique dates vs earlier history)
        if n_dates >= 80:
            recent_cutoff = unique_dates[-25]
            hist_mask = date_arr < recent_cutoff
            rec_mask = date_arr >= recent_cutoff
            psis = [
                compute_psi(X[hist_mask, j], X[rec_mask, j])
                for j in (2, 5, 10, 11, 15, 17)  # ret_20d, dist_sma20, rsi14, atr_pct, ann_vol20, rs_20d
            ]
            self.drift_psi = round(float(np.mean(psis)), 4)

        return {"auc": self.cv_auc, "brier": self.cv_brier, "psi": self.drift_psi}

    def predict_latest_prob(
        self, df: pd.DataFrame, benchmark_df: pd.DataFrame | None
    ) -> float:
        if self.model is None or df is None or len(df) < 60:
            return 0.52
        feats = compute_daily_features(df, benchmark_df)
        row = feats[META_FEATURE_COLS].iloc[-1:].to_numpy(dtype=float)
        prob = float(self.model.predict_proba(row)[0, 1])
        # Shrink extreme raw probabilities slightly toward 0.50 for calibration stability
        calibrated = 0.5 + 0.78 * (prob - 0.5)
        return round(float(max(0.20, min(0.85, calibrated))), 4)


class DailyLearningEngine:
    """Grades past trade tickets, diagnoses Type A–D mistakes, recalibrates stops/weights, and retrains meta-models."""

    def __init__(self, store: MarketMemoryStore, profile_key: str) -> None:
        self.store = store
        self.profile_key = profile_key
        self.intraday_meta = PurgedMetaModel(horizon_bars=3, pt_atr_mult=1.8, sl_atr_mult=1.25, embargo_bars=2)
        self.longterm_meta = PurgedMetaModel(horizon_bars=25, pt_atr_mult=2.8, sl_atr_mult=1.75, embargo_bars=5)

    def load_adaptive_params(self) -> AdaptiveParameters:
        saved = self.store.get_latest_adaptive_params(self.profile_key)
        return saved if saved is not None else default_adaptive_params()

    def _classify_mistake(
        self,
        sig: dict[str, Any],
        realized_r: float,
        mae_r: float,
        mfe_r: float,
        post_stop_reached_t1: bool,
    ) -> MistakeRecord:
        sig_id = int(sig["id"])
        symbol = sig["symbol"]
        horizon = sig["horizon"]
        archetype = sig.get("setup_archetype", "GENERAL")
        factors: dict[str, float] = sig.get("factor_scores", {})

        if realized_r > 0.15:
            return MistakeRecord(
                signal_id=sig_id,
                symbol=symbol,
                horizon=horizon,
                setup_archetype=archetype,
                mistake_type="NONE_VALID_WIN",
                realized_r=round(realized_r, 3),
                mae_r=round(mae_r, 3),
                mfe_r=round(mfe_r, 3),
                diagnosis="Clean positive-expectancy execution aligned with setup thesis.",
                remediation="Reinforce active factor weights and retain stop parameters.",
            )

        # Type B: Premature stop-out OR large unrealized profit giveback
        if post_stop_reached_t1:
            return MistakeRecord(
                signal_id=sig_id,
                symbol=symbol,
                horizon=horizon,
                setup_archetype=archetype,
                mistake_type="TYPE_B_STOP_OR_EXIT",
                realized_r=round(realized_r, 3),
                mae_r=round(mae_r, 3),
                mfe_r=round(mfe_r, 3),
                diagnosis="Premature stop-out: price wicked stop-loss before reversing directly to Target 1.",
                remediation="Widen ATR stop multiplier slightly toward 85th-percentile winner MAE to clear normal noise.",
            )

        if mfe_r >= 1.20 and realized_r <= 0.0:
            return MistakeRecord(
                signal_id=sig_id,
                symbol=symbol,
                horizon=horizon,
                setup_archetype=archetype,
                mistake_type="TYPE_B_STOP_OR_EXIT",
                realized_r=round(realized_r, 3),
                mae_r=round(mae_r, 3),
                mfe_r=round(mfe_r, 3),
                diagnosis=f"Profit giveback: trade reached +{mfe_r:.2f}R MFE before reversing into {realized_r:+.2f}R.",
                remediation="Enforce partial booking at Target 1 and automatic breakeven stop-shift rule.",
            )

        # Type C: Liquidity / low-volume false breakout trap
        if horizon == "intraday" and float(factors.get("rvol_confirmation", 0.0)) < 0.20 and realized_r <= -0.45:
            return MistakeRecord(
                signal_id=sig_id,
                symbol=symbol,
                horizon=horizon,
                setup_archetype=archetype,
                mistake_type="TYPE_C_LIQUIDITY_TRAP",
                realized_r=round(realized_r, 3),
                mae_r=round(mae_r, 3),
                mfe_r=round(mfe_r, 3),
                diagnosis="Low-RVOL breakout/momentum failed into liquidity sweep or midday chop.",
                remediation="Raise minimum RVOL confirmation gate for intraday breakouts.",
            )

        # Type D: Marginal friction/cost erosion
        if -0.25 <= realized_r <= 0.15 and mfe_r < 0.65:
            return MistakeRecord(
                signal_id=sig_id,
                symbol=symbol,
                horizon=horizon,
                setup_archetype=archetype,
                mistake_type="TYPE_D_FRICTION_COST",
                realized_r=round(realized_r, 3),
                mae_r=round(mae_r, 3),
                mfe_r=round(mfe_r, 3),
                diagnosis="Low-amplitude chop where spread/fees/slippage eroded marginal setup edge.",
                remediation="Increase minimum feasibility & ATR-to-cost efficiency gate.",
            )

        # Type A: Signal / regime decay
        return MistakeRecord(
            signal_id=sig_id,
            symbol=symbol,
            horizon=horizon,
            setup_archetype=archetype,
            mistake_type="TYPE_A_REGIME_DRIFT",
            realized_r=round(realized_r, 3),
            mae_r=round(mae_r, 3),
            mfe_r=round(mfe_r, 3),
            diagnosis="Direct directional thesis failure under current volatility/regime conditions.",
            remediation="Shrink underperforming factor weights via IC decay and retrain purged meta-model.",
        )

    def grade_pending_signals(self, daily_data: dict[str, pd.DataFrame]) -> tuple[int, list[MistakeRecord]]:
        """Replay actual subsequent OHLC bars against pending SQLite trade tickets and log Type A–D mistakes."""
        pending = self.store.get_unevaluated_signals(self.profile_key)
        graded = 0
        mistakes: list[MistakeRecord] = []

        for sig in pending:
            sym = sig["symbol"]
            df = daily_data.get(sym)
            if df is None or df.empty:
                continue

            sig_date = pd.Timestamp(sig["signal_date"]).tz_localize("UTC")
            subsequent = df[df.index > sig_date]
            req_bars = 1 if sig["horizon"] == "intraday" else 5
            max_bars = 3 if sig["horizon"] == "intraday" else 25
            if len(subsequent) < req_bars:
                continue

            window = subsequent.iloc[:max_bars]
            entry = float(sig["entry_price"])
            stop = float(sig["stop_loss"])
            t1 = float(sig["target_1"])
            t2 = float(sig["target_2"])
            direction = sig["direction"]
            risk = max(abs(entry - stop), entry * 0.002)

            exit_price = float(window["close"].iloc[-1])
            label = "TIMEOUT"
            stop_hit_idx: int | None = None
            max_fav_price = entry
            max_adv_price = entry

            for idx, (_, bar) in enumerate(window.iterrows()):
                hi = float(bar["high"])
                lo = float(bar["low"])
                if direction == "LONG":
                    max_fav_price = max(max_fav_price, hi)
                    max_adv_price = min(max_adv_price, lo)
                    if stop_hit_idx is None:
                        if lo <= stop:
                            stop_hit_idx = idx
                            exit_price = stop
                            label = "STOP_LOSS"
                        elif hi >= t2:
                            exit_price = t2
                            label = "TARGET_2"
                            break
                        elif hi >= t1:
                            exit_price = t1
                            label = "TARGET_1"
                            break
                elif direction == "SHORT":
                    max_fav_price = min(max_fav_price, lo)
                    max_adv_price = max(max_adv_price, hi)
                    if stop_hit_idx is None:
                        if hi >= stop:
                            stop_hit_idx = idx
                            exit_price = stop
                            label = "STOP_LOSS"
                        elif lo <= t2:
                            exit_price = t2
                            label = "TARGET_2"
                            break
                        elif lo <= t1:
                            exit_price = t1
                            label = "TARGET_1"
                            break

            # If long-term ticket hasn't hit a barrier and hasn't reached vertical time-stop yet, keep waiting
            if sig["horizon"] == "longterm" and label == "TIMEOUT" and len(subsequent) < max_bars:
                continue

            # Check whether price hit Target 1 AFTER stopping us out (Type B premature stop-out diagnostic)
            post_stop_t1 = False
            if stop_hit_idx is not None and stop_hit_idx + 1 < len(window):
                after_stop = window.iloc[stop_hit_idx + 1 :]
                if direction == "LONG" and float(after_stop["high"].max()) >= t1:
                    post_stop_t1 = True
                elif direction == "SHORT" and float(after_stop["low"].min()) <= t1:
                    post_stop_t1 = True

            if direction == "LONG":
                ret_pct = ((exit_price - entry) / entry) * 100.0
                realized_r = (exit_price - entry) / risk
                mfe_pct = ((max_fav_price - entry) / entry) * 100.0
                mae_pct = ((max_adv_price - entry) / entry) * 100.0
                mfe_r = (max_fav_price - entry) / risk
                mae_r = max(0.0, (entry - max_adv_price) / risk)
            else:
                ret_pct = ((entry - exit_price) / entry) * 100.0
                realized_r = (entry - exit_price) / risk
                mfe_pct = ((entry - max_fav_price) / entry) * 100.0
                mae_pct = ((entry - max_adv_price) / entry) * 100.0
                mfe_r = (entry - max_fav_price) / risk
                mae_r = max(0.0, (max_adv_price - entry) / risk)

            self.store.record_outcome(
                signal_id=int(sig["id"]),
                eval_horizon_days=len(window),
                exit_price=round(exit_price, 2),
                realized_return_pct=round(ret_pct, 3),
                realized_r=round(realized_r, 3),
                outcome_label=label,
                mfe_pct=round(mfe_pct, 3),
                mae_pct=round(mae_pct, 3),
                mfe_r=round(mfe_r, 3),
                mae_r=round(mae_r, 3),
                post_stop_reached_t1=post_stop_t1,
            )
            mistake = self._classify_mistake(sig, realized_r, mae_r, mfe_r, post_stop_t1)
            self.store.record_mistake(self.profile_key, mistake)
            if mistake.mistake_type != "NONE_VALID_WIN":
                mistakes.append(mistake)
            graded += 1

        return graded, mistakes

    @staticmethod
    def _adapt_factor_weights(
        prior_weights: dict[str, float],
        history: list[dict[str, Any]],
    ) -> tuple[dict[str, float], dict[str, float]]:
        """Update factor weights via Spearman IC + L2 shrinkage toward priors (prevents overfitting)."""
        if len(history) < 8:
            return dict(prior_weights), {}

        realized = np.array([float(h["realized_r"]) for h in history], dtype=float)
        ics: dict[str, float] = {}
        updated: dict[str, float] = {}

        for factor, base_w in prior_weights.items():
            vals = np.array([float(h["factor_scores"].get(factor, 0.0)) for h in history], dtype=float)
            if np.std(vals) < 1e-6 or np.std(realized) < 1e-6:
                ic = 0.0
            else:
                corr, _ = spearmanr(vals, realized)
                ic = 0.0 if np.isnan(corr) else float(corr)
            ics[factor] = round(ic, 4)
            # Shrinkage update bounded to +/-35% around prior
            multiplier = max(0.65, min(1.35, 1.0 + 0.5 * ic))
            updated[factor] = base_w * multiplier

        total = sum(updated.values()) or 1.0
        normalized = {k: round(v / total, 4) for k, v in updated.items()}
        return normalized, ics

    def run_daily_learning_cycle(
        self,
        daily_data: dict[str, pd.DataFrame],
        benchmark_df: pd.DataFrame | None,
    ) -> LearningReport:
        """Execute full daily learning: grade outcomes, diagnose mistakes, recalibrate stops/weights, retrain meta-models."""
        now = datetime.now(timezone.utc).isoformat()
        params = self.load_adaptive_params()

        # 1. Grade past live/paper trade tickets & log mistakes
        graded_now, _ = self.grade_pending_signals(daily_data)

        # 2. Retrain two-stage Purged & Embargoed Meta-Models on latest rolling history
        m_intra = self.intraday_meta.fit_from_universe(daily_data, benchmark_df)
        m_long = self.longterm_meta.fit_from_universe(daily_data, benchmark_df)

        # 3. Analyze cumulative evaluated outcomes
        all_hist = self.store.get_evaluated_history(self.profile_key, limit=500)
        intra_hist = [h for h in all_hist if h["horizon"] == "intraday"]
        long_hist = [h for h in all_hist if h["horizon"] == "longterm"]

        def _hit_rate(rows: list[dict[str, Any]]) -> float | None:
            if not rows:
                return None
            wins = sum(1 for r in rows if float(r["realized_r"]) > 0.0)
            return round((wins / len(rows)) * 100.0, 1)

        intra_hr = _hit_rate(intra_hist)
        long_hr = _hit_rate(long_hist)
        avg_r = round(float(np.mean([float(h["realized_r"]) for h in all_hist])), 3) if all_hist else None

        winners = [h for h in all_hist if float(h["realized_r"]) > 0.0]
        losers = [h for h in all_hist if float(h["realized_r"]) <= 0.0]
        avg_win_mae = round(float(np.mean([float(h.get("mae_r", 0.0)) for h in winners])), 3) if winners else None
        avg_loss_mfe = round(float(np.mean([float(h.get("mfe_r", 0.0)) for h in losers])), 3) if losers else None

        # 4. Adapt factor weights via Spearman IC + shrinkage
        new_intra_w, intra_ics = self._adapt_factor_weights(DEFAULT_INTRADAY_WEIGHTS, intra_hist)
        new_long_w, long_ics = self._adapt_factor_weights(DEFAULT_LONGTERM_WEIGHTS, long_hist)
        params.intraday_weights = new_intra_w
        params.longterm_weights = new_long_w
        combined_ics = {f"intraday.{k}": v for k, v in intra_ics.items()}
        combined_ics.update({f"longterm.{k}": v for k, v in long_ics.items()})

        # 5. MAE/MFE Stop-Loss & Feasibility Gate Recalibration from Mistake Journal
        mistake_counts = self.store.get_mistake_counts(self.profile_key)
        recent_mistakes = self.store.get_recent_mistakes(self.profile_key, limit=12)
        lessons: list[str] = []

        # Calibrate stop multipliers smoothly from historical + live winning-trade MAE
        if self.intraday_meta.winner_mae_p85 is not None:
            target_intra_mult = max(1.10, min(2.10, 1.25 * (self.intraday_meta.winner_mae_p85 + 0.15)))
            params.intraday_atr_stop_mult = round(0.70 * params.intraday_atr_stop_mult + 0.30 * target_intra_mult, 2)
        if self.longterm_meta.winner_mae_p85 is not None:
            target_long_mult = max(1.55, min(2.90, 1.75 * (self.longterm_meta.winner_mae_p85 + 0.15)))
            params.longterm_atr_stop_mult = round(0.70 * params.longterm_atr_stop_mult + 0.30 * target_long_mult, 2)

        type_b = mistake_counts.get("TYPE_B_STOP_OR_EXIT", 0)
        type_c = mistake_counts.get("TYPE_C_LIQUIDITY_TRAP", 0)
        type_d = mistake_counts.get("TYPE_D_FRICTION_COST", 0)
        total_mistakes = sum(mistake_counts.values())

        if type_b >= 2 and total_mistakes > 0 and (type_b / total_mistakes) >= 0.30:
            params.intraday_atr_stop_mult = round(min(2.20, params.intraday_atr_stop_mult + 0.08), 2)
            lessons.append(
                f"Type B stop/exit errors ({type_b}) elevated: widened intraday ATR stop multiplier to "
                f"{params.intraday_atr_stop_mult:.2f}x and reinforced T1 breakeven stop-shift."
            )

        if type_c >= 2 and total_mistakes > 0 and (type_c / total_mistakes) >= 0.25:
            params.min_rvol_gate = round(min(1.60, params.min_rvol_gate + 0.05), 2)
            lessons.append(
                f"Type C liquidity traps ({type_c}) detected: raised minimum RVOL gate to {params.min_rvol_gate:.2f}x."
            )

        if type_d >= 2 and total_mistakes > 0 and (type_d / total_mistakes) >= 0.25:
            params.min_feasibility_gate = round(min(84.0, params.min_feasibility_gate + 1.5), 1)
            lessons.append(
                f"Type D friction/chop losses ({type_d}): tightened feasibility gate to {params.min_feasibility_gate:.1f}."
            )

        # 6. Concept Drift & Circuit Breaker Evaluation
        max_psi = max(float(m_intra.get("psi") or 0.0), float(m_long.get("psi") or 0.0))
        drift_warning: str | None = None
        params.circuit_breaker_active = False
        params.circuit_breaker_reason = None

        if max_psi >= 0.30:
            drift_warning = (
                f"Elevated feature/regime drift detected (PSI={max_psi:.2f} >= 0.30). "
                "Position sizing scaled down until new regime stabilizes."
            )
            params.kelly_scale = 0.22
            lessons.append(drift_warning)
        else:
            params.kelly_scale = 0.35

        if len(all_hist) >= 12 and avg_r is not None and avg_r < -0.25:
            params.circuit_breaker_active = True
            params.circuit_breaker_reason = f"Rolling realized expectancy degraded to {avg_r:+.2f}R across {len(all_hist)} tickets"
            drift_warning = f"CIRCUIT BREAKER TRIGGERED: {params.circuit_breaker_reason}. Switching to paper-only verification."
            lessons.append(drift_warning)

        if self.intraday_meta.cv_auc is not None:
            lessons.append(
                f"Intraday Purged CV Meta-Model: AUC={self.intraday_meta.cv_auc:.3f}, "
                f"Brier={self.intraday_meta.cv_brier:.3f}, Winner MAE(p85)={self.intraday_meta.winner_mae_p85}R."
            )
        if self.longterm_meta.cv_auc is not None:
            lessons.append(
                f"Long-Term Purged CV Meta-Model: AUC={self.longterm_meta.cv_auc:.3f}, "
                f"Brier={self.longterm_meta.cv_brier:.3f}, Winner MAE(p85)={self.longterm_meta.winner_mae_p85}R."
            )
        if graded_now > 0:
            lessons.append(f"Graded {graded_now} matured trade tickets against realized market bars today.")
        elif len(all_hist) == 0:
            lessons.append(
                "Cold-start initialized: live ticket journal seeded today; outcome grading and Type A–D "
                "mistake attribution activate automatically as trading sessions elapse."
            )

        self.store.save_adaptive_params(
            self.profile_key,
            params,
            {
                "intraday_auc": self.intraday_meta.cv_auc,
                "longterm_auc": self.longterm_meta.cv_auc,
                "drift_psi": max_psi,
            },
        )

        report = LearningReport(
            timestamp=now,
            profile=self.profile_key,
            graded_signals_count=graded_now,
            cumulative_signals_evaluated=len(all_hist),
            intraday_hit_rate=intra_hr,
            longterm_hit_rate=long_hr,
            avg_realized_r=avg_r,
            avg_winner_mae_r=avg_win_mae,
            avg_loser_mfe_r=avg_loss_mfe,
            intraday_model_auc=self.intraday_meta.cv_auc,
            intraday_model_brier=self.intraday_meta.cv_brier,
            longterm_model_auc=self.longterm_meta.cv_auc,
            longterm_model_brier=self.longterm_meta.cv_brier,
            drift_psi=round(max_psi, 4),
            mistake_counts=mistake_counts,
            recent_mistakes=recent_mistakes,
            adaptive_params=params,
            factor_ics=combined_ics,
            drift_warning=drift_warning,
            daily_lessons=lessons,
        )
        self.store.save_learning_log(report)
        return report
