"""Zero-config live & historical OHLCV provider backed by Yahoo Finance v8 Chart API."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import time
from typing import Any

import pandas as pd
import requests

from market_bot.providers.base import MarketDataProvider


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


class YahooMarketProvider(MarketDataProvider):
    """Fetches daily and intraday OHLCV data via Yahoo Finance v8 chart endpoints with local caching."""

    name = "yahoo_finance"

    def __init__(
        self,
        cache_dir: Path | None = None,
        intraday_cache_ttl_sec: int = 240,
        daily_cache_ttl_sec: int = 3600,
        max_workers: int = 6,
        timeout: int = 12,
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.intraday_cache_ttl_sec = intraday_cache_ttl_sec
        self.daily_cache_ttl_sec = daily_cache_ttl_sec
        self.max_workers = max_workers
        self.timeout = timeout

    def _cache_file(self, symbol: str, interval: str, period: str) -> Path | None:
        if not self.cache_dir:
            return None
        key = hashlib.sha256(f"{symbol}|{interval}|{period}".encode("utf-8")).hexdigest()[:20]
        return self.cache_dir / f"ohlcv_{key}.json"

    def _ttl_for(self, interval: str) -> int:
        if interval.endswith("m") or interval.endswith("h"):
            return self.intraday_cache_ttl_sec
        return self.daily_cache_ttl_sec

    def _read_cache(self, path: Path | None, ttl: int) -> dict[str, Any] | None:
        if not path or not path.exists():
            return None
        age = time.time() - path.stat().st_mtime
        if age > ttl:
            return None
        try:
            with path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return None

    def _write_cache(self, path: Path | None, payload: dict[str, Any]) -> None:
        if not path:
            return
        try:
            with path.open("w", encoding="utf-8") as fh:
                json.dump(payload, fh)
        except Exception:
            pass

    def _request_chart_json(self, symbol: str, interval: str, period: str) -> dict[str, Any]:
        cache_path = self._cache_file(symbol, interval, period)
        cached = self._read_cache(cache_path, self._ttl_for(interval))
        if cached is not None:
            return cached

        urls = [
            f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
            f"https://query2.finance.yahoo.com/v8/finance/chart/{symbol}",
        ]
        params = {
            "range": period,
            "interval": interval,
            "includePrePost": "false",
            "events": "div,splits",
        }
        last_err: Exception | None = None
        for attempt in range(2):
            url = urls[attempt % len(urls)]
            try:
                resp = requests.get(url, params=params, headers=_HEADERS, timeout=self.timeout)
                if resp.status_code == 200:
                    data = resp.json()
                    self._write_cache(cache_path, data)
                    return data
                last_err = RuntimeError(f"HTTP {resp.status_code} for {symbol}")
            except Exception as exc:
                last_err = exc
            time.sleep(0.35 * (attempt + 1))

        raise RuntimeError(f"Failed fetching {symbol} ({interval}/{period}): {last_err}")

    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        period: str = "2y",
    ) -> pd.DataFrame:
        payload = self._request_chart_json(symbol, interval=interval, period=period)
        chart = payload.get("chart", {})
        results = chart.get("result") or []
        if not results:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

        item = results[0]
        timestamps = item.get("timestamp") or []
        indicators = item.get("indicators", {})
        quote_list = indicators.get("quote") or []
        if not timestamps or not quote_list:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

        q = quote_list[0]
        df = pd.DataFrame(
            {
                "open": q.get("open", []),
                "high": q.get("high", []),
                "low": q.get("low", []),
                "close": q.get("close", []),
                "volume": q.get("volume", []),
            },
            index=pd.to_datetime(timestamps, unit="s", utc=True),
        )

        # Use adjusted close for multi-day daily analysis to handle splits/dividends cleanly
        if interval == "1d":
            adj_list = indicators.get("adjclose") or []
            if adj_list and adj_list[0].get("adjclose"):
                adj = pd.Series(adj_list[0]["adjclose"], index=df.index, dtype="float64")
                raw_close = pd.to_numeric(df["close"], errors="coerce")
                ratio = (adj / raw_close).replace([float("inf"), float("-inf")], pd.NA)
                valid = ratio.notna() & (ratio > 0)
                if valid.any():
                    for col in ("open", "high", "low", "close"):
                        df[col] = pd.to_numeric(df[col], errors="coerce") * ratio.fillna(1.0)

        for col in ("open", "high", "low", "close", "volume"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df["volume"] = df["volume"].fillna(0.0)
        df = df.dropna(subset=["open", "high", "low", "close"])
        df = df[~df.index.duplicated(keep="last")].sort_index()
        return df

    def fetch_batch(
        self,
        symbols: list[str],
        interval: str = "1d",
        period: str = "2y",
    ) -> dict[str, pd.DataFrame]:
        results: dict[str, pd.DataFrame] = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            future_map = {
                pool.submit(self.fetch_ohlcv, sym, interval, period): sym for sym in symbols
            }
            for fut in as_completed(future_map):
                sym = future_map[fut]
                try:
                    df = fut.result()
                    if df is not None and not df.empty:
                        results[sym] = df
                except Exception:
                    continue
        return results


def search_global_symbols(query: str, max_results: int = 10, timeout: int = 8) -> list[dict[str, str]]:
    """Search EVERY public stock, ETF, index, crypto, commodity, or forex pair worldwide via Yahoo Finance."""
    q = query.strip()
    if not q:
        return []
    resp = requests.get(
        "https://query2.finance.yahoo.com/v1/finance/search",
        params={"q": q, "quotesCount": max_results, "newsCount": 0},
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    quotes = resp.json().get("quotes") or []
    allowed_types = {"EQUITY", "ETF", "CRYPTOCURRENCY", "FUTURE", "CURRENCY", "INDEX"}
    out: list[dict[str, str]] = []
    for item in quotes:
        sym = item.get("symbol")
        qtype = (item.get("quoteType") or "").upper()
        if not sym or (qtype and qtype not in allowed_types):
            continue
        out.append(
            {
                "symbol": sym,
                "name": item.get("shortname") or item.get("longname") or sym,
                "exchange": item.get("exchDisp") or item.get("exchange") or "Global Market",
                "type": qtype or "EQUITY",
            }
        )
    return out


def fetch_symbol_metadata(symbol: str, timeout: int = 8) -> dict[str, str]:
    """Fetch exact currency, exchange, and full name metadata for any global ticker."""
    resp = requests.get(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
        params={"range": "5d", "interval": "1d", "includePrePost": "false"},
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    meta = resp.json().get("chart", {}).get("result", [{}])[0].get("meta", {})
    currency = meta.get("currency") or "USD"
    currency_map = {
        "INR": "₹",
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "GBp": "p",
        "JPY": "¥",
        "HKD": "HK$",
        "KRW": "₩",
        "TWD": "NT$",
        "AUD": "A$",
        "CAD": "C$",
        "SGD": "S$",
        "BRL": "R$",
        "SAR": "SAR ",
        "CHF": "CHF ",
        "DKK": "kr ",
        "CNY": "¥",
    }
    return {
        "symbol": symbol,
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "exchange": meta.get("fullExchangeName") or meta.get("exchangeName") or "Global Market",
        "currency": currency,
        "currency_symbol": currency_map.get(currency, f"{currency} "),
        "timezone": meta.get("exchangeTimezoneName") or "UTC",
    }
