"""Core typed data models for institutional trade preparation, regime analysis, and mistake learning."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class NewsItem:
    symbol: str
    title: str
    published: str
    source: str
    link: str
    sentiment_score: float  # -1.0 (bearish) to +1.0 (bullish)
    catalysts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NewsSummary:
    symbol: str
    article_count: int
    avg_sentiment: float
    catalysts: list[str]
    top_headlines: list[NewsItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "article_count": self.article_count,
            "avg_sentiment": round(self.avg_sentiment, 4),
            "catalysts": self.catalysts,
            "top_headlines": [h.to_dict() for h in self.top_headlines],
        }


@dataclass
class SectorAssessment:
    sector: str
    symbols: list[str]
    avg_return_20d: float
    avg_return_60d: float
    relative_strength_vs_bench: float
    breadth_above_50dma: float
    trend_status: str  # LEADING, IMPROVING, WEAKENING, LAGGING
    score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MarketRegime:
    timestamp: str
    profile: str
    benchmark_symbol: str
    benchmark_price: float
    benchmark_trend: str  # BULLISH, NEUTRAL_CHOP, BEARISH
    volatility_regime: str  # LOW_VOL, NORMAL_VOL, HIGH_VOL_STRESS
    volatility_value: float | None
    breadth_above_50dma: float
    breadth_above_200dma: float
    recommended_intraday_style: str
    recommended_longterm_stance: str
    where_to_trade: list[str]
    risk_exposure_cap_pct: float
    sector_rankings: list[SectorAssessment] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            **{k: v for k, v in asdict(self).items() if k != "sector_rankings"},
            "sector_rankings": [s.to_dict() for s in self.sector_rankings],
        }


@dataclass
class TradeTicket:
    """Complete ready-to-execute trade ticket prepared by the bot (review & execute only)."""

    timestamp: str
    symbol: str
    sector: str
    horizon: str  # "intraday" | "longterm"
    setup_archetype: str  # e.g. VWAP_RECLAIM_LONG, ORB_VOLUME_BREAKOUT, LIQUIDITY_SWEEP_LONG, BASE_BREAKOUT_ACCUMULATE
    action: str  # READY_LONG, READY_SHORT, WATCHLIST, AVOID
    direction: str  # LONG, SHORT, NEUTRAL
    feasibility_score: float  # 0-100 execution & structural quality gate
    conviction: float  # 0-100 combined alpha score
    meta_probability: float  # 0.0-1.0 calibrated meta-model P(win)
    expected_r_net: float  # Net expected R-multiple after costs & slippage
    current_price: float
    entry_zone: tuple[float, float]
    stop_loss: float
    target_1: float
    target_2: float
    risk_reward_t1: float
    risk_reward_t2: float
    time_stop: str  # Vertical barrier exit rule
    kelly_fraction_used: float
    suggested_position_pct: float
    suggested_quantity: int
    capital_required: float
    max_loss_amount: float
    factor_scores: dict[str, float]
    reasons: list[str]
    invalidation_rules: list[str]
    risks: list[str]
    news_sentiment: float = 0.0
    catalysts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["entry_zone"] = [round(self.entry_zone[0], 2), round(self.entry_zone[1], 2)]
        return d


# Backwards-compatible alias
TradeRecommendation = TradeTicket


@dataclass
class FutureOpportunity:
    timestamp: str
    symbol: str
    sector: str
    horizon: str
    setup_type: str  # VOLATILITY_SQUEEZE, VCP_BASE_BREAKOUT, TREND_PULLBACK, LIQUIDITY_SWEEP_WATCH, SECTOR_ROTATION_EMERGING
    readiness_score: float  # 0 to 100
    trigger_level: float
    invalidation_level: float
    current_price: float
    distance_to_trigger_pct: float
    persistence_days: int
    thesis: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MistakeRecord:
    signal_id: int
    symbol: str
    horizon: str
    setup_archetype: str
    mistake_type: str  # TYPE_A_REGIME_DRIFT, TYPE_B_STOP_OR_EXIT, TYPE_C_LIQUIDITY_TRAP, TYPE_D_FRICTION_COST, NONE_VALID_WIN
    realized_r: float
    mae_r: float
    mfe_r: float
    diagnosis: str
    remediation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AdaptiveParameters:
    """Learned parameters updated continuously from realized outcomes and MAE/MFE feedback."""

    intraday_weights: dict[str, float]
    longterm_weights: dict[str, float]
    intraday_atr_stop_mult: float = 1.4
    longterm_atr_stop_mult: float = 2.0
    kelly_scale: float = 0.35
    min_rvol_gate: float = 1.15
    min_feasibility_gate: float = 72.0
    circuit_breaker_active: bool = False
    circuit_breaker_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LearningReport:
    timestamp: str
    profile: str
    graded_signals_count: int
    cumulative_signals_evaluated: int
    intraday_hit_rate: float | None
    longterm_hit_rate: float | None
    avg_realized_r: float | None
    avg_winner_mae_r: float | None
    avg_loser_mfe_r: float | None
    intraday_model_auc: float | None
    intraday_model_brier: float | None
    longterm_model_auc: float | None
    longterm_model_brier: float | None
    drift_psi: float | None
    mistake_counts: dict[str, int]
    recent_mistakes: list[MistakeRecord]
    adaptive_params: AdaptiveParameters
    factor_ics: dict[str, float]
    drift_warning: str | None
    daily_lessons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            **{
                k: v
                for k, v in asdict(self).items()
                if k not in ("recent_mistakes", "adaptive_params")
            },
            "recent_mistakes": [m.to_dict() for m in self.recent_mistakes],
            "adaptive_params": self.adaptive_params.to_dict(),
        }


@dataclass
class BacktestSummary:
    profile: str
    horizon: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return_pct: float
    cagr_pct: float
    benchmark_return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    win_rate_pct: float
    profit_factor: float
    expectancy_r: float
    avg_winner_mae_r: float
    avg_mfe_r: float
    total_trades: int
    total_costs_paid: float
    equity_curve: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IntelligenceBrief:
    generated_at: str
    profile: str
    profile_name: str
    currency_symbol: str
    capital_used: float
    provider_name: str
    regime: MarketRegime
    intraday_tickets: list[TradeTicket]
    longterm_tickets: list[TradeTicket]
    future_opportunities: list[FutureOpportunity]
    learning: LearningReport
    all_intraday: list[TradeTicket] = field(default_factory=list)
    all_longterm: list[TradeTicket] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "profile": self.profile,
            "profile_name": self.profile_name,
            "currency_symbol": self.currency_symbol,
            "capital_used": self.capital_used,
            "provider_name": self.provider_name,
            "regime": self.regime.to_dict(),
            "intraday_tickets": [p.to_dict() for p in self.intraday_tickets],
            "longterm_tickets": [p.to_dict() for p in self.longterm_tickets],
            "future_opportunities": [o.to_dict() for o in self.future_opportunities],
            "learning": self.learning.to_dict(),
            "all_intraday": [p.to_dict() for p in self.all_intraday],
            "all_longterm": [p.to_dict() for p in self.all_longterm],
        }
