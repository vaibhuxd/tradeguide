"""Comprehensive unit & integration tests for the Institutional Market Intelligence & Mistake-Learning Bot."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from market_bot.analyzers.intraday import analyze_intraday_symbol
from market_bot.analyzers.longterm import analyze_longterm_symbol
from market_bot.backtest import run_walkforward_backtest
from market_bot.config import load_config
from market_bot.engine import MarketIntelligenceEngine
from market_bot.indicators import (
    compute_daily_features,
    detect_liquidity_sweep,
    fractional_kelly_fraction,
    session_vwap_bands,
    triple_barrier_labels,
)
from market_bot.learner import DailyLearningEngine, default_adaptive_params
from market_bot.models import TradeTicket
from market_bot.providers.base import MarketDataProvider
from market_bot.regime import analyze_market_regime
from market_bot.storage import MarketMemoryStore


def _make_daily_ohlcv(
    n_days: int = 260,
    start_price: float = 1000.0,
    drift: float = 0.0012,
    vol: float = 0.014,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp("2026-12-24", tz="UTC"), periods=n_days)
    rets = rng.normal(drift, vol, size=n_days)
    close = start_price * np.exp(np.cumsum(rets))
    open_ = close * (1.0 + rng.normal(0.0, 0.003, size=n_days))
    high = np.maximum(open_, close) * (1.0 + rng.uniform(0.002, 0.012, size=n_days))
    low = np.minimum(open_, close) * (1.0 - rng.uniform(0.002, 0.012, size=n_days))
    volume = rng.integers(300_000, 1_500_000, size=n_days).astype(float)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume},
        index=dates,
    )


def _make_intraday_ohlcv(n_bars: int = 80, start_price: float = 1200.0, trend: float = 0.0007, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range(end=pd.Timestamp("2026-12-24 10:00", tz="UTC"), periods=n_bars, freq="15min")
    rets = rng.normal(trend, 0.003, size=n_bars)
    close = start_price * np.exp(np.cumsum(rets))
    open_ = np.r_[start_price, close[:-1]]
    high = np.maximum(open_, close) * (1.0 + rng.uniform(0.0005, 0.0035, size=n_bars))
    low = np.minimum(open_, close) * (1.0 - rng.uniform(0.0005, 0.0035, size=n_bars))
    volume = rng.integers(15_000, 80_000, size=n_bars).astype(float)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume},
        index=idx,
    )


class _MockMarketProvider(MarketDataProvider):
    name = "mock_provider"

    def __init__(self, symbols: list[str]) -> None:
        self._daily = {
            sym: _make_daily_ohlcv(280, start_price=800 + i * 75, drift=0.001 + (i % 4) * 0.0004, seed=100 + i)
            for i, sym in enumerate(symbols)
        }
        self._intraday = {
            sym: _make_intraday_ohlcv(80, start_price=float(self._daily[sym]["close"].iloc[-1]), seed=200 + i)
            for i, sym in enumerate(symbols)
        }

    def fetch_ohlcv(self, symbol: str, interval: str = "1d", period: str = "2y") -> pd.DataFrame:
        if interval.endswith("m"):
            return self._intraday.get(symbol, pd.DataFrame())
        return self._daily.get(symbol, pd.DataFrame())


def test_liquidity_sweep_detection() -> None:
    df = _make_intraday_ohlcv(30, start_price=500.0, trend=0.0, seed=11)
    # Force clean swing low over lookback window, then inject a bullish liquidity sweep on final bar
    prior_low = float(df["low"].iloc[-15:-3].min())
    df.iloc[-1, df.columns.get_loc("open")] = prior_low + 2.0
    df.iloc[-1, df.columns.get_loc("low")] = prior_low - 6.0  # sweeps stops below swing low
    df.iloc[-1, df.columns.get_loc("close")] = prior_low + 4.0  # snaps back above
    df.iloc[-1, df.columns.get_loc("high")] = prior_low + 5.0
    df.iloc[-1, df.columns.get_loc("volume")] = float(df["volume"].mean()) * 2.5

    sweep_type, strength = detect_liquidity_sweep(df, lookback=12)
    assert sweep_type == "BULLISH_SWEEP"
    assert strength >= 0.6


def test_fractional_kelly_respects_risk_cap_and_zero_edge() -> None:
    raw, capped = fractional_kelly_fraction(win_prob=0.60, payoff_ratio=2.2, kelly_scale=0.35, max_risk_fraction=0.01)
    assert raw > 0.0
    assert capped <= 0.01

    raw_neg, capped_neg = fractional_kelly_fraction(win_prob=0.30, payoff_ratio=1.2, kelly_scale=0.35, max_risk_fraction=0.01)
    assert raw_neg == 0.0
    assert capped_neg == 0.0


def test_triple_barrier_labels_path_dependency() -> None:
    df = _make_daily_ohlcv(120, drift=0.002, vol=0.012, seed=5)
    tb = triple_barrier_labels(df, horizon_bars=10, pt_atr_mult=2.0, sl_atr_mult=1.2)
    valid = tb.dropna(subset=["label"])
    assert len(valid) > 50
    assert set(valid["label"].unique()).issubset({0.0, 1.0})
    assert (valid["mae_r"] >= 0.0).all()
    assert (valid["mfe_r"] >= 0.0).all()


def test_vwap_bands_and_daily_features_clean() -> None:
    idf = _make_intraday_ohlcv(60)
    vb = session_vwap_bands(idf)
    assert {"vwap", "vwap_upper_1", "vwap_lower_1", "vwap_z"}.issubset(vb.columns)
    assert not vb.isna().any().any()

    ddf = _make_daily_ohlcv(260)
    bdf = _make_daily_ohlcv(260, seed=99)
    feats = compute_daily_features(ddf, bdf)
    assert not feats.isna().any().any()
    assert "vcp_contraction" in feats.columns


def test_dual_horizon_trade_tickets_and_risk_sizing(tmp_path: Path) -> None:
    cfg = load_config("india_nse", data_dir=tmp_path / "data", reports_dir=tmp_path / "reports", enable_news=False)
    bench = _make_daily_ohlcv(260, drift=0.001, seed=1)
    stock = _make_daily_ohlcv(260, start_price=1500.0, drift=0.0022, vol=0.011, seed=2)
    intra = _make_intraday_ohlcv(80, start_price=float(stock["close"].iloc[-1]), trend=0.0012, seed=3)

    regime = analyze_market_regime(cfg.profile, {"RELIANCE.NS": stock}, bench, None)
    adaptive = default_adaptive_params()
    capital = 1_000_000.0

    lt = analyze_longterm_symbol("RELIANCE.NS", "Energy & Industrials", stock, bench, regime, cfg, adaptive, 0.65, capital)
    assert lt is not None
    assert lt.stop_loss < lt.current_price < lt.target_1 < lt.target_2
    assert lt.max_loss_amount <= capital * (cfg.risk.max_risk_per_trade_pct / 100.0) * 1.05
    assert len(lt.invalidation_rules) >= 3

    it = analyze_intraday_symbol("RELIANCE.NS", "Energy & Industrials", intra, stock, regime, cfg, adaptive, 0.64, capital)
    assert it is not None
    if it.direction == "LONG":
        assert it.stop_loss < it.current_price < it.target_1 < it.target_2
    elif it.direction == "SHORT":
        assert it.stop_loss > it.current_price > it.target_1 > it.target_2
    assert it.max_loss_amount <= capital * (cfg.risk.max_risk_per_trade_pct / 100.0) * 1.05


def test_mistake_taxonomy_and_adaptive_learning(tmp_path: Path) -> None:
    store = MarketMemoryStore(tmp_path / "test.db")
    learner = DailyLearningEngine(store, "india_nse")

    # Seed two synthetic tickets from 10 days ago to test Type B (premature stop-out) & Type C (liquidity trap)
    sig_date = "2026-12-10T09:30:00+00:00"
    t_premature = TradeTicket(
        timestamp=sig_date,
        symbol="TEST_B.NS",
        sector="IT",
        horizon="intraday",
        setup_archetype="ORB_VOLUME_BREAKOUT",
        action="READY_LONG",
        direction="LONG",
        feasibility_score=82.0,
        conviction=75.0,
        meta_probability=0.62,
        expected_r_net=0.4,
        current_price=100.0,
        entry_zone=(99.5, 100.5),
        stop_loss=98.0,
        target_1=103.0,
        target_2=106.0,
        risk_reward_t1=1.5,
        risk_reward_t2=3.0,
        time_stop="EOD",
        kelly_fraction_used=0.05,
        suggested_position_pct=10.0,
        suggested_quantity=100,
        capital_required=10000.0,
        max_loss_amount=200.0,
        factor_scores={"rvol_confirmation": 0.65, "vwap_structure": 0.5},
        reasons=["test"],
        invalidation_rules=["test"],
        risks=[],
    )
    t_trap = TradeTicket(
        timestamp=sig_date,
        symbol="TEST_C.NS",
        sector="IT",
        horizon="intraday",
        setup_archetype="ORB_VOLUME_BREAKOUT",
        action="READY_LONG",
        direction="LONG",
        feasibility_score=74.0,
        conviction=66.0,
        meta_probability=0.55,
        expected_r_net=0.2,
        current_price=200.0,
        entry_zone=(199.5, 200.5),
        stop_loss=196.0,
        target_1=206.0,
        target_2=210.0,
        risk_reward_t1=1.5,
        risk_reward_t2=2.5,
        time_stop="EOD",
        kelly_fraction_used=0.04,
        suggested_position_pct=8.0,
        suggested_quantity=50,
        capital_required=10000.0,
        max_loss_amount=200.0,
        factor_scores={"rvol_confirmation": 0.05, "vwap_structure": 0.3},
        reasons=["test"],
        invalidation_rules=["test"],
        risks=[],
    )
    store.save_signals("india_nse", [t_premature, t_trap])

    # Subsequent bars: TEST_B dips to 97.5 (stops out) on day 1, then rockets to 105 (past T1=103) on day 2 -> Type B!
    dates = pd.bdate_range("2026-12-11", periods=4, tz="UTC")
    df_b = pd.DataFrame(
        {
            "open": [99.5, 99.0, 103.5, 104.5],
            "high": [100.5, 105.0, 105.5, 106.0],
            "low": [97.5, 98.5, 102.0, 103.5],
            "close": [98.8, 104.2, 104.8, 105.0],
            "volume": [1e6, 1.5e6, 1.2e6, 1.1e6],
        },
        index=dates,
    )
    # TEST_C drops straight through stop without ever reaching T1, with low rvol_confirmation -> Type C!
    df_c = pd.DataFrame(
        {
            "open": [199.0, 194.0, 192.0, 191.0],
            "high": [200.0, 195.0, 193.0, 192.0],
            "low": [195.0, 191.0, 190.0, 189.0],
            "close": [195.5, 192.0, 191.0, 190.0],
            "volume": [5e5, 6e5, 5e5, 5e5],
        },
        index=dates,
    )

    graded, mistakes = learner.grade_pending_signals({"TEST_B.NS": df_b, "TEST_C.NS": df_c})
    assert graded == 2
    types = {m.symbol: m.mistake_type for m in mistakes}
    assert types["TEST_B.NS"] == "TYPE_B_STOP_OR_EXIT"
    assert types["TEST_C.NS"] == "TYPE_C_LIQUIDITY_TRAP"


def test_full_engine_and_backtest_end_to_end(tmp_path: Path) -> None:
    cfg = load_config("india_nse", data_dir=tmp_path / "data", reports_dir=tmp_path / "reports", enable_news=False)
    all_syms = list(cfg.profile.symbols) + [cfg.profile.benchmark, cfg.profile.volatility_index]
    provider = _MockMarketProvider(all_syms)
    engine = MarketIntelligenceEngine(cfg, market_provider=provider)

    brief = engine.run_daily_cycle(capital=1_000_000.0, top_n=5, send_alerts=False)
    assert brief.regime.benchmark_symbol == "^NSEI"
    assert len(brief.intraday_tickets) > 0
    assert len(brief.longterm_tickets) > 0
    assert brief.learning.intraday_model_auc is not None
    assert brief.learning.longterm_model_auc is not None
    assert (cfg.reports_dir / "latest_india_nse.md").exists()
    assert (cfg.reports_dir / "latest_india_nse.json").exists()

    bt = engine.run_backtest(horizon="longterm", initial_capital=1_000_000.0)
    assert bt.initial_capital == 1_000_000.0
    assert len(bt.equity_curve) > 0
    assert bt.total_costs_paid >= 0.0


def test_purged_meta_model_handles_second_resolution_timestamps() -> None:
    """Ensure Purged CV works identically on pandas datetime64[s, UTC] returned by Yahoo API."""
    from market_bot.learner import PurgedMetaModel

    bench = _make_daily_ohlcv(260, seed=1)
    bench.index = pd.to_datetime([int(ts.timestamp()) for ts in bench.index], unit="s", utc=True)
    universe = {}
    for i in range(6):
        df = _make_daily_ohlcv(260, drift=0.001 + i * 0.0003, seed=20 + i)
        df.index = pd.to_datetime([int(ts.timestamp()) for ts in df.index], unit="s", utc=True)
        universe[f"SYM{i}.NS"] = df

    meta = PurgedMetaModel(horizon_bars=5, pt_atr_mult=1.8, sl_atr_mult=1.25, embargo_bars=2)
    metrics = meta.fit_from_universe(universe, bench)
    assert metrics["auc"] is not None
    assert metrics["brier"] is not None
    assert 0.20 <= meta.predict_latest_prob(universe["SYM0.NS"], bench) <= 0.85


def test_web_ui_and_execution_journal_api(tmp_path: Path) -> None:
    import threading
    import requests
    from market_bot.web import create_dashboard_server

    server = create_dashboard_server(
        host="127.0.0.1",
        port=0,
        reports_dir=tmp_path / "reports",
        data_dir=tmp_path / "data",
        default_profile="india_nse",
    )
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{port}"
        r_html = requests.get(f"{base}/", timeout=5)
        assert r_html.status_code == 200
        assert "TradeGuide" in r_html.text

        assert requests.get(f"{base}/assets/styles.css", timeout=5).status_code == 200
        assert requests.get(f"{base}/assets/app.js", timeout=5).status_code == 200

        r_prof = requests.get(f"{base}/api/profiles", timeout=5)
        assert r_prof.status_code == 200
        assert "india_nse" in r_prof.json()["profiles"]

        # Log an executed trade and then close it to verify P&L and R-multiple calculation
        r_log = requests.post(
            f"{base}/api/executions",
            json={
                "profile": "india_nse",
                "symbol": "HDFCBANK.NS",
                "horizon": "longterm",
                "direction": "LONG",
                "setup_archetype": "STAGE2_PULLBACK_ACCUMULATE",
                "order_type": "LIMIT",
                "entry_price": 860.0,
                "stop_loss": 840.0,
                "target_1": 900.0,
                "target_2": 930.0,
                "quantity": 50,
                "notes": "Test entry",
            },
            timeout=5,
        )
        assert r_log.status_code == 201
        exec_id = r_log.json()["execution"]["id"]

        r_close = requests.post(
            f"{base}/api/executions/close",
            json={"id": exec_id, "exit_price": 900.0, "notes": "Hit Target 1"},
            timeout=5,
        )
        assert r_close.status_code == 200
        closed = r_close.json()["execution"]
        assert closed["status"] == "CLOSED"
        assert closed["realized_pnl"] == 2000.0
        assert closed["realized_r"] == 2.0

        r_list = requests.get(f"{base}/api/executions?profile=india_nse", timeout=5)
        assert r_list.status_code == 200
        assert len(r_list.json()["executions"]) == 1

        # Verify /api/insider returns 400 when symbol missing
        r_bad_ins = requests.get(f"{base}/api/insider", timeout=5)
        assert r_bad_ins.status_code == 400
    finally:
        server.shutdown()
        server.server_close()


def test_verified_insider_provider_classification_and_xml_parsing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify official SEC Form 4 XML parsing and signal summary without relying on live network."""
    from market_bot.providers.insider import VerifiedInsiderProvider

    sample_xml = """<?xml version="1.0"?>
    <ownershipDocument>
      <reportingOwner>
        <reportingOwnerId><rptOwnerName>Jensen Huang</rptOwnerName></reportingOwnerId>
        <reportingOwnerRelationship>
          <isDirector>1</isDirector>
          <isOfficer>1</isOfficer>
          <officerTitle>President and CEO</officerTitle>
        </reportingOwnerRelationship>
      </reportingOwner>
      <nonDerivativeTable>
        <nonDerivativeTransaction>
          <transactionDate><value>2026-12-18</value></transactionDate>
          <transactionCoding><transactionCode>P</transactionCode></transactionCoding>
          <transactionAmounts>
            <transactionShares><value>10000</value></transactionShares>
            <transactionPricePerShare><value>135.50</value></transactionPricePerShare>
          </transactionAmounts>
        </nonDerivativeTransaction>
      </nonDerivativeTable>
    </ownershipDocument>"""

    class _FakeResp:
        def __init__(self, status_code: int = 200, text: str = "", json_data=None) -> None:
            self.status_code = status_code
            self.text = text
            self._json = json_data

        def json(self):
            return self._json

        def raise_for_status(self):
            return None

    def _fake_get(url: str, headers=None, timeout=10):
        if "company_tickers.json" in url:
            return _FakeResp(json_data={"0": {"cik_str": 1045810, "ticker": "NVDA", "title": "NVIDIA CORP"}})
        if "submissions/CIK0001045810.json" in url:
            return _FakeResp(
                json_data={
                    "filings": {
                        "recent": {
                            "form": ["4"],
                            "accessionNumber": ["0001045810-26-000123"],
                            "filingDate": ["2026-12-19"],
                            "primaryDocument": ["xslF345X05/form4.xml"],
                        }
                    }
                }
            )
        if url.endswith("/form4.xml"):
            return _FakeResp(text=sample_xml)
        return _FakeResp(status_code=404)

    monkeypatch.setattr("market_bot.providers.insider.requests.get", _fake_get)
    monkeypatch.setattr("market_bot.providers.insider.time.sleep", lambda _: None)

    prov = VerifiedInsiderProvider(cache_dir=tmp_path / "cache")
    intel = prov.get_company_insider_intel("NVDA", company_label="NVIDIA")
    assert intel["insider_signal"] == "INSIDER_BUYING"
    assert intel["open_market_buys"] == 1
    assert intel["buy_value_usd"] == 1_355_000.0
    assert len(intel["filings"]) == 1
    f0 = intel["filings"][0]
    assert f0["insider_name"] == "Jensen Huang"
    assert f0["role"] == "President and CEO"
    assert f0["plain_action"] == "Executive Bought Shares"
    assert f0["source_url"].startswith("https://www.sec.gov/Archives/edgar/data/1045810/")

