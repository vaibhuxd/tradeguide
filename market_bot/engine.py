"""End-to-end daily orchestration engine uniting data ingestion, learning, regime analysis, and trade tickets."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd

from market_bot.alerts import dispatch_alerts
from market_bot.analyzers.intraday import analyze_intraday_symbol
from market_bot.analyzers.longterm import analyze_longterm_symbol
from market_bot.analyzers.opportunities import scan_future_opportunities
from market_bot.backtest import run_walkforward_backtest
from market_bot.config import BotConfig
from market_bot.learner import DailyLearningEngine
from market_bot.models import BacktestSummary, IntelligenceBrief, LearningReport, NewsSummary, TradeTicket
from market_bot.providers import build_market_provider, build_news_provider
from market_bot.providers.base import MarketDataProvider
from market_bot.regime import analyze_market_regime
from market_bot.storage import MarketMemoryStore


class MarketIntelligenceEngine:
    """Master pipeline coordinating daily learning, market regime detection, and ready-to-execute trade preparation."""

    def __init__(
        self,
        config: BotConfig,
        market_provider: MarketDataProvider | None = None,
        store: MarketMemoryStore | None = None,
    ) -> None:
        self.config = config
        self.config.ensure_dirs()
        self.provider = market_provider or build_market_provider(config)
        self.news_provider = build_news_provider(config) if config.enable_news else None
        self.store = store or MarketMemoryStore(config.db_path)
        self.learner = DailyLearningEngine(self.store, config.profile.key)

    def _fetch_universe_data(
        self, include_intraday: bool = True
    ) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], pd.DataFrame | None, pd.DataFrame | None]:
        profile = self.config.profile
        symbols = list(profile.symbols)
        extras = [s for s in (profile.benchmark, profile.volatility_index) if s and s not in symbols]
        daily_data = self.provider.fetch_batch(symbols + extras, interval="1d", period="2y")

        benchmark_df = daily_data.get(profile.benchmark)
        vol_df = daily_data.get(profile.volatility_index) if profile.volatility_index else None

        intraday_data: dict[str, pd.DataFrame] = {}
        if include_intraday:
            tradable_syms = [s for s in symbols if not s.startswith("^")]
            intraday_data = self.provider.fetch_batch(tradable_syms, interval="15m", period="5d")

        return daily_data, intraday_data, benchmark_df, vol_df

    def run_learning_only(self) -> LearningReport:
        daily_data, _, benchmark_df, _ = self._fetch_universe_data(include_intraday=False)
        return self.learner.run_daily_learning_cycle(daily_data, benchmark_df)

    def run_backtest(
        self, horizon: str = "longterm", initial_capital: float | None = None
    ) -> BacktestSummary:
        daily_data, _, benchmark_df, _ = self._fetch_universe_data(include_intraday=False)
        return run_walkforward_backtest(
            config=self.config,
            daily_data=daily_data,
            benchmark_df=benchmark_df,
            horizon=horizon,
            initial_capital=initial_capital,
        )

    def run_daily_cycle(
        self,
        capital: float | None = None,
        top_n: int = 6,
        send_alerts: bool = False,
    ) -> IntelligenceBrief:
        """Execute full daily learning + market analysis + ready-to-execute trade ticket generation."""
        use_capital = float(capital or self.config.risk.default_capital)
        profile = self.config.profile

        # 1. Ingest daily + intraday market bars
        daily_data, intraday_data, benchmark_df, vol_df = self._fetch_universe_data(include_intraday=True)

        # 2. Run Daily Learning FIRST (grade past tickets, log Type A–D mistakes, recalibrate stops/weights, retrain meta-models)
        learning_report = self.learner.run_daily_learning_cycle(daily_data, benchmark_df)
        adaptive = learning_report.adaptive_params

        # 3. Classify Market Regime & 'Where to Trade' sector rotation
        regime = analyze_market_regime(profile, daily_data, benchmark_df, vol_df)
        self.store.save_regime(regime)

        # 4. Fetch News & Catalyst Intelligence for tradable symbols
        tradable_syms = [s for s in profile.symbols if not s.startswith("^")]
        news_map: dict[str, NewsSummary] = {}
        if self.news_provider is not None:
            news_map = self.news_provider.fetch_batch(tradable_syms, max_items=5)

        # 5. Prepare Dual-Horizon Ready-to-Execute Trade Tickets
        all_intraday: list[TradeTicket] = []
        all_longterm: list[TradeTicket] = []

        for sym in tradable_syms:
            sector = profile.sector_for(sym)
            d_df = daily_data.get(sym)
            i_df = intraday_data.get(sym)
            news = news_map.get(sym)

            if i_df is not None and not i_df.empty:
                intra_prob = self.learner.intraday_meta.predict_latest_prob(d_df, benchmark_df)
                ticket = analyze_intraday_symbol(
                    symbol=sym,
                    sector=sector,
                    intraday_df=i_df,
                    daily_df=d_df,
                    regime=regime,
                    config=self.config,
                    adaptive=adaptive,
                    meta_probability=intra_prob,
                    capital=use_capital,
                    news=news,
                )
                if ticket is not None:
                    all_intraday.append(ticket)

            if d_df is not None and not d_df.empty:
                long_prob = self.learner.longterm_meta.predict_latest_prob(d_df, benchmark_df)
                ticket = analyze_longterm_symbol(
                    symbol=sym,
                    sector=sector,
                    daily_df=d_df,
                    benchmark_df=benchmark_df,
                    regime=regime,
                    config=self.config,
                    adaptive=adaptive,
                    meta_probability=long_prob,
                    capital=use_capital,
                    news=news,
                )
                if ticket is not None:
                    all_longterm.append(ticket)

        # Sort by Ready status -> Expected Net R -> Feasibility -> Conviction
        def _rank_key(t: TradeTicket) -> tuple[int, float, float, float]:
            tier = 2 if t.action.startswith("READY_") else (1 if t.action == "WATCHLIST" else 0)
            return (tier, t.expected_r_net, t.feasibility_score, t.conviction)

        all_intraday.sort(key=_rank_key, reverse=True)
        all_longterm.sort(key=_rank_key, reverse=True)

        intraday_top = all_intraday[:top_n]
        longterm_top = all_longterm[:top_n]

        # 6. Persist actionable signals into SQLite memory so tomorrow's learning cycle grades them
        actionable_to_log = [
            t for t in (intraday_top + longterm_top) if t.direction != "NEUTRAL" and t.action != "AVOID"
        ]
        self.store.save_signals(profile.key, actionable_to_log)

        # 7. Track emerging future opportunities BEFORE breakout triggers
        future_opps = scan_future_opportunities(
            profile=profile,
            daily_data=daily_data,
            intraday_data=intraday_data,
            benchmark_df=benchmark_df,
            regime=regime,
            store=self.store,
        )

        brief = IntelligenceBrief(
            generated_at=datetime.now(timezone.utc).isoformat(),
            profile=profile.key,
            profile_name=profile.name,
            currency_symbol=profile.currency_symbol,
            capital_used=use_capital,
            provider_name=self.provider.name,
            regime=regime,
            intraday_tickets=intraday_top,
            longterm_tickets=longterm_top,
            future_opportunities=future_opps,
            learning=learning_report,
            all_intraday=all_intraday,
            all_longterm=all_longterm,
        )

        self._persist_brief_files(brief)
        if send_alerts:
            dispatch_alerts(brief)
        return brief

    def _persist_brief_files(self, brief: IntelligenceBrief) -> tuple[Path, Path]:
        from market_bot.reporter import render_markdown_report

        date_tag = brief.generated_at[:10]
        json_latest = self.config.reports_dir / f"latest_{brief.profile}.json"
        json_dated = self.config.reports_dir / f"brief_{brief.profile}_{date_tag}.json"
        md_latest = self.config.reports_dir / f"latest_{brief.profile}.md"
        md_dated = self.config.reports_dir / f"brief_{brief.profile}_{date_tag}.md"

        json_text = json.dumps(brief.to_dict(), indent=2)
        md_text = render_markdown_report(brief)

        for path, text in (
            (json_latest, json_text),
            (json_dated, json_text),
            (md_latest, md_text),
            (md_dated, md_text),
        ):
            path.write_text(text, encoding="utf-8")
        return json_latest, md_latest
