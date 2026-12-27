# Institutional Market Intelligence & Continuous Mistake-Learning Bot

A dual-horizon (**Intraday 15m Microstructure** + **Long-Term Stage-2 Trend/VCP/RS**) trading-intelligence and continuous-learning bot designed to prepare **Ready-to-Execute Trade Tickets** (entry zone, MAE-calibrated stop-loss, Target 1 / Target 2, vertical time stop, exact Fractional Kelly share quantity, and invalidation rules) while learning daily from realized market outcomes and its own mistakes.

## Key Capabilities

1. **Market Regime & "Where to Trade" Rotation (`regime.py`)**
   - Classifies benchmark trend (`BULLISH` / `NEUTRAL_CHOP` / `BEARISH`), volatility regime (`LOW_VOL` / `NORMAL_VOL` / `HIGH_VOL_STRESS`), market breadth (`>50DMA`, `>200DMA`), and ranks sectors (`LEADING`, `IMPROVING`, `WEAKENING`, `LAGGING`).
   - Enforces dynamic portfolio exposure caps (`100%` / `70%` / `40%`).

2. **Ready-to-Execute Dual-Horizon Trade Tickets (`analyzers/`)**
   - **Intraday Engine:** Auction Market Theory session VWAP ±1σ/±2σ bands, Opening Range Breakout (ORB), institutional **Liquidity Sweep** (stop-run & absorption) detection, RVOL confirmation, EMA 9/21, higher-timeframe alignment, and news catalysts.
   - **Long-Term Engine:** Minervini Stage-2 Trend Template (6 checks), 12–1M skip-month momentum, Relative Strength vs. benchmark, Volatility Contraction Pattern (VCP) base tightness, and volatility-adjusted risk control.
   - **Strict Feasibility Gate:** Filters out illiquid, high-friction, low-R:R noise so surfaced tickets have clean structure, verified cost-to-target efficiency, exact share count (`Fractional Kelly` capped by `max_risk_per_trade_pct`), and explicit pre-entry invalidation rules.

3. **Continuous Daily Mistake-Learning Engine (`learner.py` + `storage.py`)**
   - **Triple-Barrier Labeling & Two-Stage Meta-Labeling** (Marcos López de Prado) validated via **Purged & Embargoed Chronological Cross-Validation** (no lookahead leakage).
   - **Automated Type A–D Mistake Taxonomy:** Grades matured SQLite trade tickets against subsequent real OHLC bars, computing exact realized R, **MAE**, **MFE**, and whether a stopped-out trade later reversed to hit Target 1:
     - `TYPE_A_REGIME_DRIFT`: Down-weights decaying factors via Spearman IC shrinkage & retrains purged meta-model.
     - `TYPE_B_STOP_OR_EXIT`: Recalibrates ATR stop-loss multipliers toward rolling 85th-percentile winning MAE and enforces T1 breakeven stop-shift.
     - `TYPE_C_LIQUIDITY_TRAP`: Raises minimum intraday RVOL confirmation gate.
     - `TYPE_D_FRICTION_COST`: Tightens minimum feasibility gate.
   - **Concept Drift PSI & Circuit Breaker:** Detects feature/regime shifts (`PSI >= 0.30`) and scales down Kelly sizing or switches to paper-only verification if realized expectancy degrades.

4. **Pre-Breakout Future Opportunity Radar (`analyzers/opportunities.py`)**
   - Surfaces coiling VCP bases, Bollinger volatility squeezes, Stage-2 pullbacks, and live liquidity sweeps *before* breakout triggers fire, tracking multi-day persistence in SQLite.

5. **Cost-Aware Walk-Forward Backtester (`backtest.py`)**
   - Tests causal trade rules net of brokerage, STT/exchange/stamp fees, and slippage against benchmark returns.

---

## Quick Start

```powershell
# 1. List available market profiles (india_nse, us_markets, global_multi_asset)
python -m market_bot profiles

# 2. Run full daily learning cycle + Ready-to-Execute Trade Tickets (India NSE, ₹10,00,000 capital)
python -m market_bot run --profile india_nse --capital 1000000

# 3. Focused intraday or long-term scan
python -m market_bot intraday --profile india_nse --capital 1000000
python -m market_bot longterm --profile us_markets --capital 50000

# 4. Run daily outcome grading, mistake audit, and meta-model retraining
python -m market_bot learn --profile india_nse

# 5. Run realistic walk-forward historical backtest (net of costs & slippage)
python -m market_bot backtest --profile india_nse --horizon longterm --capital 1000000
python -m market_bot backtest --profile india_nse --horizon intraday --capital 1000000

# 6. Launch interactive dark-mode local Web Dashboard (http://127.0.0.1:8765)
python -m market_bot serve --profile india_nse --port 8765
```

Reports are automatically written to `reports/latest_<profile>.md` and `reports/latest_<profile>.json`, and all persistent learning state lives in `data/market_bot.db`.

---

## Upgrading to Paid / Real-Time Data Feeds & Alerts

The bot works out of the box using Yahoo Finance (`15m` intraday + `2y` daily) and Google News RSS. To switch to institutional/broker feeds or enable push alerts, set environment variables (never hardcode secrets in files):

- **Zerodha Kite Connect (India NSE/BSE/MCX):**
  ```powershell
  $env:MARKET_BOT_PROVIDER = "kite"
  $env:KITE_API_KEY = "<your_api_key>"
  $env:KITE_ACCESS_TOKEN = "<your_daily_2fa_access_token>"
  ```
- **Polygon.io (US / Global Equities):**
  ```powershell
  $env:MARKET_BOT_PROVIDER = "polygon"
  $env:POLYGON_API_KEY = "<your_polygon_key>"
  ```
- **Telegram / Webhook Trade Ticket Alerts (with `--alert`):**
  ```powershell
  $env:TELEGRAM_BOT_TOKEN = "<bot_token>"
  $env:TELEGRAM_CHAT_ID = "<chat_id>"
  # Or generic webhook (Discord/Slack):
  $env:ALERT_WEBHOOK_URL = "https://..."
  ```

## Automated Daily Learning Schedule (Windows)

Register weekday pre-market ticket generation (`08:50`) and post-market mistake learning (`16:15`):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_daily_schedule.ps1 -Profile india_nse -Capital 1000000
```

> **Compliance & Execution Note:** This software is an analytical decision-support and trade-preparation system—it does not place live broker orders automatically. Verify every ticket on your broker terminal, validate strategy performance via paper trading before risking live capital, and ensure any future automated execution complies with SEBI / local exchange rules (Static IP whitelisting, daily 2FA login, and order-rate limits).
