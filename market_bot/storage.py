"""SQLite persistence layer for trade tickets, realized outcomes, MAE/MFE mistake journal, and adaptive parameters."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from market_bot.models import (
    AdaptiveParameters,
    FutureOpportunity,
    LearningReport,
    MarketRegime,
    MistakeRecord,
    TradeTicket,
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    signal_date TEXT NOT NULL,
    profile TEXT NOT NULL,
    symbol TEXT NOT NULL,
    sector TEXT NOT NULL,
    horizon TEXT NOT NULL,
    setup_archetype TEXT NOT NULL DEFAULT 'GENERAL',
    action TEXT NOT NULL,
    direction TEXT NOT NULL,
    feasibility_score REAL NOT NULL DEFAULT 0.0,
    conviction REAL NOT NULL,
    meta_probability REAL NOT NULL,
    entry_price REAL NOT NULL,
    stop_loss REAL NOT NULL,
    target_1 REAL NOT NULL,
    target_2 REAL NOT NULL,
    risk_reward REAL NOT NULL,
    factor_scores_json TEXT NOT NULL,
    reasons_json TEXT NOT NULL,
    evaluated INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_signals_eval
    ON signals(profile, horizon, evaluated, signal_date);

CREATE TABLE IF NOT EXISTS signal_outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id INTEGER NOT NULL UNIQUE,
    evaluated_at TEXT NOT NULL,
    eval_horizon_days INTEGER NOT NULL,
    exit_price REAL NOT NULL,
    realized_return_pct REAL NOT NULL,
    realized_r REAL NOT NULL,
    outcome_label TEXT NOT NULL,
    mfe_pct REAL NOT NULL,
    mae_pct REAL NOT NULL,
    mfe_r REAL NOT NULL DEFAULT 0.0,
    mae_r REAL NOT NULL DEFAULT 0.0,
    post_stop_reached_t1 INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(signal_id) REFERENCES signals(id)
);

CREATE TABLE IF NOT EXISTS mistake_journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    profile TEXT NOT NULL,
    signal_id INTEGER NOT NULL UNIQUE,
    symbol TEXT NOT NULL,
    horizon TEXT NOT NULL,
    setup_archetype TEXT NOT NULL,
    mistake_type TEXT NOT NULL,
    realized_r REAL NOT NULL,
    mae_r REAL NOT NULL,
    mfe_r REAL NOT NULL,
    diagnosis TEXT NOT NULL,
    remediation TEXT NOT NULL,
    FOREIGN KEY(signal_id) REFERENCES signals(id)
);

CREATE TABLE IF NOT EXISTS adaptive_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    updated_at TEXT NOT NULL,
    profile TEXT NOT NULL,
    params_json TEXT NOT NULL,
    metrics_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_regimes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    regime_date TEXT NOT NULL,
    profile TEXT NOT NULL,
    benchmark_symbol TEXT NOT NULL,
    benchmark_price REAL NOT NULL,
    benchmark_trend TEXT NOT NULL,
    volatility_regime TEXT NOT NULL,
    breadth_above_50dma REAL NOT NULL,
    breadth_above_200dma REAL NOT NULL,
    payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS opportunity_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_date TEXT NOT NULL,
    profile TEXT NOT NULL,
    symbol TEXT NOT NULL,
    horizon TEXT NOT NULL,
    setup_type TEXT NOT NULL,
    readiness_score REAL NOT NULL,
    trigger_level REAL NOT NULL,
    UNIQUE(recorded_date, profile, symbol, horizon, setup_type)
);

CREATE TABLE IF NOT EXISTS learning_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    profile TEXT NOT NULL,
    payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    closed_at TEXT,
    profile TEXT NOT NULL,
    symbol TEXT NOT NULL,
    horizon TEXT NOT NULL,
    direction TEXT NOT NULL,
    setup_archetype TEXT NOT NULL,
    order_type TEXT NOT NULL,
    entry_price REAL NOT NULL,
    stop_loss REAL NOT NULL,
    target_1 REAL NOT NULL,
    target_2 REAL NOT NULL,
    quantity INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN',
    exit_price REAL,
    realized_pnl REAL,
    realized_r REAL,
    notes TEXT DEFAULT ''
);
"""


class MarketMemoryStore:
    """Stores prepared trade tickets, triple-barrier outcomes, mistake taxonomy, and learned parameters."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def save_signals(self, profile: str, tickets: list[TradeTicket]) -> int:
        """Persist actionable (non-neutral) tickets; deduplicates per date/symbol/horizon."""
        if not tickets:
            return 0
        saved = 0
        with self._connect() as conn:
            for sig in tickets:
                if sig.direction == "NEUTRAL":
                    continue
                sig_date = sig.timestamp[:10]
                exists = conn.execute(
                    """
                    SELECT id FROM signals
                    WHERE signal_date = ? AND profile = ? AND symbol = ? AND horizon = ?
                    """,
                    (sig_date, profile, sig.symbol, sig.horizon),
                ).fetchone()
                if exists:
                    conn.execute(
                        """
                        UPDATE signals
                        SET created_at=?, setup_archetype=?, action=?, direction=?,
                            feasibility_score=?, conviction=?, meta_probability=?,
                            entry_price=?, stop_loss=?, target_1=?, target_2=?, risk_reward=?,
                            factor_scores_json=?, reasons_json=?
                        WHERE id=?
                        """,
                        (
                            sig.timestamp,
                            sig.setup_archetype,
                            sig.action,
                            sig.direction,
                            sig.feasibility_score,
                            sig.conviction,
                            sig.meta_probability,
                            sig.current_price,
                            sig.stop_loss,
                            sig.target_1,
                            sig.target_2,
                            sig.risk_reward_t2,
                            json.dumps(sig.factor_scores),
                            json.dumps(sig.reasons),
                            exists["id"],
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO signals (
                            created_at, signal_date, profile, symbol, sector, horizon,
                            setup_archetype, action, direction, feasibility_score, conviction,
                            meta_probability, entry_price, stop_loss, target_1, target_2,
                            risk_reward, factor_scores_json, reasons_json, evaluated
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                        """,
                        (
                            sig.timestamp,
                            sig_date,
                            profile,
                            sig.symbol,
                            sig.sector,
                            sig.horizon,
                            sig.setup_archetype,
                            sig.action,
                            sig.direction,
                            sig.feasibility_score,
                            sig.conviction,
                            sig.meta_probability,
                            sig.current_price,
                            sig.stop_loss,
                            sig.target_1,
                            sig.target_2,
                            sig.risk_reward_t2,
                            json.dumps(sig.factor_scores),
                            json.dumps(sig.reasons),
                        ),
                    )
                    saved += 1
        return saved

    def get_unevaluated_signals(self, profile: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM signals
                WHERE profile = ? AND evaluated = 0
                ORDER BY signal_date ASC
                """,
                (profile,),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["factor_scores"] = json.loads(d.pop("factor_scores_json"))
                d["reasons"] = json.loads(d.pop("reasons_json"))
                out.append(d)
            return out

    def record_outcome(
        self,
        signal_id: int,
        eval_horizon_days: int,
        exit_price: float,
        realized_return_pct: float,
        realized_r: float,
        outcome_label: str,
        mfe_pct: float,
        mae_pct: float,
        mfe_r: float = 0.0,
        mae_r: float = 0.0,
        post_stop_reached_t1: bool = False,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO signal_outcomes (
                    signal_id, evaluated_at, eval_horizon_days, exit_price,
                    realized_return_pct, realized_r, outcome_label,
                    mfe_pct, mae_pct, mfe_r, mae_r, post_stop_reached_t1
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    signal_id,
                    now,
                    eval_horizon_days,
                    exit_price,
                    realized_return_pct,
                    realized_r,
                    outcome_label,
                    mfe_pct,
                    mae_pct,
                    mfe_r,
                    mae_r,
                    1 if post_stop_reached_t1 else 0,
                ),
            )
            conn.execute("UPDATE signals SET evaluated = 1 WHERE id = ?", (signal_id,))

    def record_mistake(self, profile: str, mistake: MistakeRecord) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO mistake_journal (
                    recorded_at, profile, signal_id, symbol, horizon, setup_archetype,
                    mistake_type, realized_r, mae_r, mfe_r, diagnosis, remediation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    profile,
                    mistake.signal_id,
                    mistake.symbol,
                    mistake.horizon,
                    mistake.setup_archetype,
                    mistake.mistake_type,
                    mistake.realized_r,
                    mistake.mae_r,
                    mistake.mfe_r,
                    mistake.diagnosis,
                    mistake.remediation,
                ),
            )

    def get_recent_mistakes(self, profile: str, limit: int = 20) -> list[MistakeRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT signal_id, symbol, horizon, setup_archetype, mistake_type,
                       realized_r, mae_r, mfe_r, diagnosis, remediation
                FROM mistake_journal
                WHERE profile = ? AND mistake_type != 'NONE_VALID_WIN'
                ORDER BY id DESC LIMIT ?
                """,
                (profile, limit),
            ).fetchall()
            return [MistakeRecord(**dict(r)) for r in rows]

    def get_mistake_counts(self, profile: str) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT mistake_type, COUNT(*) AS cnt
                FROM mistake_journal
                WHERE profile = ? AND mistake_type != 'NONE_VALID_WIN'
                GROUP BY mistake_type
                """,
                (profile,),
            ).fetchall()
            return {r["mistake_type"]: int(r["cnt"]) for r in rows}

    def get_evaluated_history(
        self, profile: str, horizon: str | None = None, limit: int = 500
    ) -> list[dict[str, Any]]:
        query = """
            SELECT s.*, o.evaluated_at, o.eval_horizon_days, o.exit_price,
                   o.realized_return_pct, o.realized_r, o.outcome_label,
                   o.mfe_pct, o.mae_pct, o.mfe_r, o.mae_r, o.post_stop_reached_t1
            FROM signals s
            JOIN signal_outcomes o ON s.id = o.signal_id
            WHERE s.profile = ?
        """
        params: list[Any] = [profile]
        if horizon:
            query += " AND s.horizon = ?"
            params.append(horizon)
        query += " ORDER BY s.signal_date DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["factor_scores"] = json.loads(d.pop("factor_scores_json"))
                d["reasons"] = json.loads(d.pop("reasons_json"))
                out.append(d)
            return out

    def save_adaptive_params(
        self, profile: str, params: AdaptiveParameters, metrics: dict[str, Any]
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO adaptive_state (updated_at, profile, params_json, metrics_json)
                VALUES (?, ?, ?, ?)
                """,
                (now, profile, json.dumps(params.to_dict()), json.dumps(metrics)),
            )

    def get_latest_adaptive_params(self, profile: str) -> AdaptiveParameters | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT params_json FROM adaptive_state
                WHERE profile = ?
                ORDER BY id DESC LIMIT 1
                """,
                (profile,),
            ).fetchone()
            if not row:
                return None
            return AdaptiveParameters(**json.loads(row["params_json"]))

    def save_regime(self, regime: MarketRegime) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO daily_regimes (
                    recorded_at, regime_date, profile, benchmark_symbol, benchmark_price,
                    benchmark_trend, volatility_regime, breadth_above_50dma,
                    breadth_above_200dma, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    regime.timestamp,
                    regime.timestamp[:10],
                    regime.profile,
                    regime.benchmark_symbol,
                    regime.benchmark_price,
                    regime.benchmark_trend,
                    regime.volatility_regime,
                    regime.breadth_above_50dma,
                    regime.breadth_above_200dma,
                    json.dumps(regime.to_dict()),
                ),
            )

    def record_opportunities(self, profile: str, opportunities: list[FutureOpportunity]) -> None:
        with self._connect() as conn:
            for opp in opportunities:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO opportunity_history (
                        recorded_date, profile, symbol, horizon, setup_type,
                        readiness_score, trigger_level
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        opp.timestamp[:10],
                        profile,
                        opp.symbol,
                        opp.horizon,
                        opp.setup_type,
                        opp.readiness_score,
                        opp.trigger_level,
                    ),
                )

    def get_opportunity_persistence(self, profile: str, symbol: str, setup_type: str) -> int:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(DISTINCT recorded_date) AS days
                FROM opportunity_history
                WHERE profile = ? AND symbol = ? AND setup_type = ?
                """,
                (profile, symbol, setup_type),
            ).fetchone()
            return int(row["days"]) if row else 0

    def save_learning_log(self, report: LearningReport) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO learning_logs (recorded_at, profile, payload_json)
                VALUES (?, ?, ?)
                """,
                (report.timestamp, report.profile, json.dumps(report.to_dict())),
            )

    def get_recent_learning_logs(self, profile: str, limit: int = 10) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT payload_json FROM learning_logs
                WHERE profile = ?
                ORDER BY id DESC LIMIT ?
                """,
                (profile, limit),
            ).fetchall()
            return [json.loads(r["payload_json"]) for r in rows]

    def log_user_execution(
        self,
        profile: str,
        symbol: str,
        horizon: str,
        direction: str,
        setup_archetype: str,
        order_type: str,
        entry_price: float,
        stop_loss: float,
        target_1: float,
        target_2: float,
        quantity: int,
        notes: str = "",
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO user_executions (
                    created_at, profile, symbol, horizon, direction, setup_archetype,
                    order_type, entry_price, stop_loss, target_1, target_2, quantity, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
                """,
                (
                    now,
                    profile,
                    symbol,
                    horizon,
                    direction,
                    setup_archetype,
                    order_type,
                    entry_price,
                    stop_loss,
                    target_1,
                    target_2,
                    quantity,
                    notes,
                ),
            )
            row = conn.execute("SELECT * FROM user_executions WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

    def close_user_execution(
        self, execution_id: int, exit_price: float, notes: str | None = None
    ) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM user_executions WHERE id = ?", (execution_id,)).fetchone()
            if not row:
                return None
            entry = float(row["entry_price"])
            stop = float(row["stop_loss"])
            qty = int(row["quantity"])
            direction = row["direction"]
            risk_unit = max(abs(entry - stop), entry * 0.002)
            if direction == "SHORT":
                pnl = (entry - exit_price) * qty
                r_val = (entry - exit_price) / risk_unit
            else:
                pnl = (exit_price - entry) * qty
                r_val = (exit_price - entry) / risk_unit
            merged_notes = notes if notes is not None else (row["notes"] or "")
            conn.execute(
                """
                UPDATE user_executions
                SET closed_at=?, status='CLOSED', exit_price=?, realized_pnl=?, realized_r=?, notes=?
                WHERE id=?
                """,
                (now, round(exit_price, 2), round(pnl, 2), round(r_val, 3), merged_notes, execution_id),
            )
            updated = conn.execute("SELECT * FROM user_executions WHERE id = ?", (execution_id,)).fetchone()
            return dict(updated)

    def list_user_executions(self, profile: str, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM user_executions
                WHERE profile = ?
                ORDER BY CASE WHEN status = 'OPEN' THEN 0 ELSE 1 END, id DESC
                LIMIT ?
                """,
                (profile, limit),
            ).fetchall()
            return [dict(r) for r in rows]
