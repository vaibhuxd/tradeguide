"""Institutional Trading Desk Web Server & JSON APIs (zero extra dependencies)."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from market_bot.analyzers.intraday import analyze_intraday_symbol
from market_bot.analyzers.longterm import analyze_longterm_symbol
from market_bot.config import DEFAULT_DATA_DIR, DEFAULT_REPORTS_DIR, list_profiles, load_config
from market_bot.engine import MarketIntelligenceEngine
from market_bot.indicators import session_vwap_bands, sma
from market_bot.learner import default_adaptive_params
from market_bot.providers import build_market_provider
from market_bot.providers.insider import VerifiedInsiderProvider
from market_bot.providers.yahoo import fetch_symbol_metadata, search_global_symbols
from market_bot.regime import analyze_market_regime
from market_bot.storage import MarketMemoryStore


UI_DIR = Path(__file__).resolve().parent / "ui"


def _build_chart_payload(
    profile: str,
    symbol: str,
    horizon: str,
    data_dir: Path,
    reports_dir: Path,
) -> dict[str, Any]:
    cfg = load_config(profile_name=profile, data_dir=data_dir, reports_dir=reports_dir, enable_news=False)
    provider = build_market_provider(cfg)

    if horizon == "intraday":
        df = provider.fetch_ohlcv(symbol, interval="15m", period="5d")
        if df.empty:
            return {"symbol": symbol, "horizon": horizon, "candles": [], "overlays": {}}
        df = df.tail(90).copy()
        vb = session_vwap_bands(df)
        candles = [
            {
                "t": ts.strftime("%m-%d %H:%M"),
                "o": round(float(row["open"]), 2),
                "h": round(float(row["high"]), 2),
                "l": round(float(row["low"]), 2),
                "c": round(float(row["close"]), 2),
                "v": round(float(row["volume"]), 0),
            }
            for ts, row in df.iterrows()
        ]
        overlays = {
            "vwap": [round(float(x), 2) for x in vb["vwap"].tolist()],
            "vwap_upper": [round(float(x), 2) for x in vb["vwap_upper_1"].tolist()],
            "vwap_lower": [round(float(x), 2) for x in vb["vwap_lower_1"].tolist()],
        }
        return {"symbol": symbol, "horizon": horizon, "currency_symbol": cfg.profile.currency_symbol, "candles": candles, "overlays": overlays}

    df = provider.fetch_ohlcv(symbol, interval="1d", period="2y")
    if df.empty:
        return {"symbol": symbol, "horizon": horizon, "candles": [], "overlays": {}}
    sma20 = sma(df["close"], 20)
    sma50 = sma(df["close"], 50)
    sma200 = sma(df["close"], 200)
    tail_idx = df.index[-130:]
    sub = df.loc[tail_idx]
    candles = [
        {
            "t": ts.strftime("%Y-%m-%d"),
            "o": round(float(row["open"]), 2),
            "h": round(float(row["high"]), 2),
            "l": round(float(row["low"]), 2),
            "c": round(float(row["close"]), 2),
            "v": round(float(row["volume"]), 0),
        }
        for ts, row in sub.iterrows()
    ]
    overlays = {
        "sma20": [round(float(x), 2) if x == x else None for x in sma20.loc[tail_idx].tolist()],
        "sma50": [round(float(x), 2) if x == x else None for x in sma50.loc[tail_idx].tolist()],
        "sma200": [round(float(x), 2) if x == x else None for x in sma200.loc[tail_idx].tolist()],
    }
    return {"symbol": symbol, "horizon": horizon, "currency_symbol": cfg.profile.currency_symbol, "candles": candles, "overlays": overlays}


def create_dashboard_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    reports_dir: Path | None = None,
    data_dir: Path | None = None,
    default_profile: str = "india_nse",
) -> ThreadingHTTPServer:
    rep_dir = Path(reports_dir or DEFAULT_REPORTS_DIR)
    dat_dir = Path(data_dir or DEFAULT_DATA_DIR)
    rep_dir.mkdir(parents=True, exist_ok=True)
    dat_dir.mkdir(parents=True, exist_ok=True)
    profiles = list_profiles()
    store = MarketMemoryStore(dat_dir / "market_bot.db")
    insider_provider = VerifiedInsiderProvider(cache_dir=dat_dir / "cache")

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, payload: Any, status: int = 200) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_file(self, path: Path) -> None:
            if not path.exists() or not path.is_file():
                self.send_response(404)
                self.end_headers()
                return
            mime, _ = mimetypes.guess_type(str(path))
            content_type = mime or "application/octet-stream"
            if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
                content_type += "; charset=utf-8"
            raw = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_body_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode("utf-8"))
            except Exception:
                return {}

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/" or path == "/index.html":
                self._send_file(UI_DIR / "index.html")
                return

            if path.startswith("/assets/"):
                rel = Path(path.replace("/assets/", "")).name
                self._send_file(UI_DIR / rel)
                return

            if path.startswith("/data/"):
                rel = Path(path.replace("/data/", "")).name
                docs_data = UI_DIR.parent.parent / "docs" / "data" / rel
                self._send_file(docs_data)
                return

            if path == "/api/profiles":
                details = []
                for p in profiles:
                    cfg = load_config(profile_name=p, data_dir=dat_dir, reports_dir=rep_dir, enable_news=False)
                    details.append(
                        {
                            "key": p,
                            "name": cfg.profile.name,
                            "currency": cfg.profile.currency,
                            "currency_symbol": cfg.profile.currency_symbol,
                            "benchmark": cfg.profile.benchmark,
                            "default_capital": cfg.risk.default_capital,
                            "symbol_count": len(cfg.profile.symbols),
                        }
                    )
                self._send_json({"profiles": profiles, "details": details, "default_profile": default_profile})
                return

            if path == "/api/latest":
                prof = qs.get("profile", [default_profile])[0]
                if prof not in profiles:
                    self._send_json({"error": "Invalid profile"}, status=400)
                    return
                report_path = rep_dir / f"latest_{prof}.json"
                if not report_path.exists():
                    self._send_json({"error": "No report generated yet for this profile."}, status=404)
                    return
                self._send_json(json.loads(report_path.read_text(encoding="utf-8")))
                return

            if path == "/api/chart":
                prof = qs.get("profile", [default_profile])[0]
                sym = qs.get("symbol", [""])[0]
                horizon = qs.get("horizon", ["longterm"])[0]
                if prof not in profiles or not sym:
                    self._send_json({"error": "Missing or invalid profile/symbol"}, status=400)
                    return
                try:
                    payload = _build_chart_payload(prof, sym, horizon, dat_dir, rep_dir)
                    self._send_json(payload)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/quote":
                sym = qs.get("symbol", [""])[0]
                syms_csv = qs.get("symbols", [""])[0]
                cfg = load_config(profile_name=default_profile, data_dir=dat_dir, reports_dir=rep_dir, enable_news=False)
                provider = build_market_provider(cfg)
                try:
                    if syms_csv:
                        req_syms = [s.strip() for s in syms_csv.split(",") if s.strip()][:15]
                        batch = provider.fetch_batch(req_syms, interval="15m", period="5d")
                        quotes = {}
                        for s, df in batch.items():
                            if not df.empty:
                                quotes[s] = {"symbol": s, "price": round(float(df["close"].iloc[-1]), 2)}
                        self._send_json({"quotes": quotes})
                        return
                    if not sym:
                        self._send_json({"error": "Missing symbol"}, status=400)
                        return
                    df = provider.fetch_ohlcv(sym, interval="15m", period="5d")
                    if df.empty:
                        df = provider.fetch_ohlcv(sym, interval="1d", period="5d")
                    if df.empty:
                        self._send_json({"error": "No quote data"}, status=404)
                        return
                    self._send_json({"symbol": sym, "price": round(float(df["close"].iloc[-1]), 2)})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/backtest":
                prof = qs.get("profile", [default_profile])[0]
                horizon = qs.get("horizon", ["longterm"])[0]
                cap_str = qs.get("capital", [None])[0]
                if prof not in profiles or horizon not in ("longterm", "intraday"):
                    self._send_json({"error": "Invalid profile or horizon"}, status=400)
                    return
                try:
                    cap = float(cap_str) if cap_str else None
                    cfg = load_config(profile_name=prof, data_dir=dat_dir, reports_dir=rep_dir, enable_news=False)
                    eng = MarketIntelligenceEngine(cfg)
                    bt = eng.run_backtest(horizon=horizon, initial_capital=cap)
                    self._send_json(bt.to_dict())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/executions":
                prof = qs.get("profile", [default_profile])[0]
                if prof not in profiles:
                    self._send_json({"error": "Invalid profile"}, status=400)
                    return
                self._send_json({"executions": store.list_user_executions(prof)})
                return

            if path == "/api/search":
                q = qs.get("q", [""])[0].strip()
                if not q:
                    self._send_json({"results": []})
                    return
                try:
                    self._send_json({"results": search_global_symbols(q, max_results=12)})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/insider":
                sym = qs.get("symbol", [""])[0].strip()
                name = qs.get("name", [""])[0].strip() or None
                if not sym:
                    self._send_json({"error": "Missing symbol"}, status=400)
                    return
                try:
                    self._send_json(insider_provider.get_company_insider_intel(sym, company_label=name))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/analyze":
                sym = qs.get("symbol", [""])[0].strip()
                horizon = qs.get("horizon", ["longterm"])[0]
                cap_str = qs.get("capital", ["100000"])[0]
                if not sym:
                    self._send_json({"error": "Missing symbol"}, status=400)
                    return
                try:
                    cap = max(100.0, float(cap_str))
                    cfg = load_config(profile_name=default_profile, data_dir=dat_dir, reports_dir=rep_dir, enable_news=False)
                    provider = build_market_provider(cfg)
                    meta = fetch_symbol_metadata(sym)
                    daily_df = provider.fetch_ohlcv(sym, interval="1d", period="2y")
                    intra_df = provider.fetch_ohlcv(sym, interval="15m", period="5d")
                    bench_sym = "^NSEI" if sym.endswith(".NS") or sym.endswith(".BO") else "SPY"
                    bench_df = provider.fetch_ohlcv(bench_sym, interval="1d", period="2y")
                    regime = analyze_market_regime(cfg.profile, {sym: daily_df}, bench_df, None)
                    adaptive = default_adaptive_params()

                    lt_ticket = analyze_longterm_symbol(
                        symbol=sym,
                        sector=meta["exchange"],
                        daily_df=daily_df,
                        benchmark_df=bench_df,
                        regime=regime,
                        config=cfg,
                        adaptive=adaptive,
                        meta_probability=0.58,
                        capital=cap,
                    )
                    it_ticket = analyze_intraday_symbol(
                        symbol=sym,
                        sector=meta["exchange"],
                        intraday_df=intra_df,
                        daily_df=daily_df,
                        regime=regime,
                        config=cfg,
                        adaptive=adaptive,
                        meta_probability=0.56,
                        capital=cap,
                    )
                    chosen = it_ticket if (horizon == "intraday" and it_ticket is not None) else (lt_ticket or it_ticket)
                    if chosen is None:
                        self._send_json({"error": f"Not enough price history found for {sym}"}, status=404)
                        return
                    chart = _build_chart_payload(default_profile, sym, chosen.horizon, dat_dir, rep_dir)
                    self._send_json(
                        {
                            "meta": meta,
                            "ticket": chosen.to_dict(),
                            "longterm": lt_ticket.to_dict() if lt_ticket else None,
                            "intraday": it_ticket.to_dict() if it_ticket else None,
                            "chart": chart,
                        }
                    )
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)
            body = self._read_body_json()

            if path == "/api/refresh":
                prof = body.get("profile") or qs.get("profile", [default_profile])[0]
                if prof not in profiles:
                    self._send_json({"error": "Invalid profile"}, status=400)
                    return
                cap = body.get("capital") or qs.get("capital", [None])[0]
                use_news = body.get("enable_news", True)
                try:
                    cfg = load_config(
                        profile_name=prof,
                        data_dir=dat_dir,
                        reports_dir=rep_dir,
                        enable_news=bool(use_news),
                    )
                    engine = MarketIntelligenceEngine(cfg)
                    brief = engine.run_daily_cycle(capital=float(cap) if cap else None)
                    self._send_json(brief.to_dict())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/learn":
                prof = body.get("profile") or qs.get("profile", [default_profile])[0]
                if prof not in profiles:
                    self._send_json({"error": "Invalid profile"}, status=400)
                    return
                try:
                    cfg = load_config(profile_name=prof, data_dir=dat_dir, reports_dir=rep_dir, enable_news=False)
                    engine = MarketIntelligenceEngine(cfg)
                    rep = engine.run_learning_only()
                    self._send_json(rep.to_dict())
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/executions":
                prof = body.get("profile", default_profile)
                if prof not in profiles:
                    self._send_json({"error": "Invalid profile"}, status=400)
                    return
                try:
                    rec = store.log_user_execution(
                        profile=prof,
                        symbol=str(body["symbol"]),
                        horizon=str(body.get("horizon", "intraday")),
                        direction=str(body.get("direction", "LONG")),
                        setup_archetype=str(body.get("setup_archetype", "MANUAL")),
                        order_type=str(body.get("order_type", "LIMIT")),
                        entry_price=float(body["entry_price"]),
                        stop_loss=float(body["stop_loss"]),
                        target_1=float(body["target_1"]),
                        target_2=float(body["target_2"]),
                        quantity=int(body["quantity"]),
                        notes=str(body.get("notes", "")),
                    )
                    self._send_json({"execution": rec}, status=201)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/executions/close":
                try:
                    exec_id = int(body["id"])
                    exit_price = float(body["exit_price"])
                    notes = body.get("notes")
                    updated = store.close_user_execution(exec_id, exit_price, notes)
                    if not updated:
                        self._send_json({"error": "Execution not found"}, status=404)
                        return
                    self._send_json({"execution": updated})
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            self.send_response(404)
            self.end_headers()

        def log_message(self, format: str, *args) -> None:
            return

    return ThreadingHTTPServer((host, port), Handler)


def start_dashboard_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    reports_dir: Path | None = None,
    data_dir: Path | None = None,
    default_profile: str = "india_nse",
) -> None:
    server = create_dashboard_server(
        host=host,
        port=port,
        reports_dir=reports_dir,
        data_dir=data_dir,
        default_profile=default_profile,
    )
    print(f"Market Bot Trading Desk live at http://{host}:{port}  (Press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
