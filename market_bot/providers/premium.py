"""Pluggable paid/institutional data feed adapters (Polygon.io and Zerodha Kite Connect).

These activate automatically when API keys are supplied via environment variables:
  - Polygon.io: POLYGON_API_KEY + MARKET_BOT_PROVIDER=polygon
  - Zerodha Kite Connect: KITE_API_KEY + KITE_ACCESS_TOKEN + MARKET_BOT_PROVIDER=kite
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import pandas as pd
import requests

from market_bot.providers.base import MarketDataProvider


class PolygonMarketProvider(MarketDataProvider):
    """Institutional-grade US/Global Equities, FX & Crypto OHLCV via Polygon.io REST API."""

    name = "polygon_io"

    def __init__(self, api_key: str, timeout: int = 15) -> None:
        if not api_key:
            raise ValueError("POLYGON_API_KEY is required for PolygonMarketProvider.")
        self.api_key = api_key
        self.timeout = timeout

    @staticmethod
    def _parse_interval(interval: str) -> tuple[int, str]:
        mapping = {
            "1m": (1, "minute"),
            "5m": (5, "minute"),
            "15m": (15, "minute"),
            "30m": (30, "minute"),
            "1h": (1, "hour"),
            "1d": (1, "day"),
        }
        return mapping.get(interval, (1, "day"))

    @staticmethod
    def _period_to_days(period: str) -> int:
        if period.endswith("d"):
            return int(period[:-1])
        if period.endswith("mo"):
            return int(period[:-2]) * 30
        if period.endswith("y"):
            return int(period[:-1]) * 365
        return 365

    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        period: str = "2y",
    ) -> pd.DataFrame:
        mult, span = self._parse_interval(interval)
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(days=self._period_to_days(period))
        url = (
            f"https://api.polygon.io/v2/aggs/ticker/{symbol}/range/"
            f"{mult}/{span}/{start_dt.strftime('%Y-%m-%d')}/{end_dt.strftime('%Y-%m-%d')}"
        )
        resp = requests.get(
            url,
            params={"adjusted": "true", "sort": "asc", "limit": 50000, "apiKey": self.api_key},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        rows = resp.json().get("results") or []
        if not rows:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

        df = pd.DataFrame(
            {
                "open": [r["o"] for r in rows],
                "high": [r["h"] for r in rows],
                "low": [r["l"] for r in rows],
                "close": [r["c"] for r in rows],
                "volume": [r.get("v", 0.0) for r in rows],
            },
            index=pd.to_datetime([r["t"] for r in rows], unit="ms", utc=True),
        )
        return df.sort_index()


class ZerodhaKiteProvider(MarketDataProvider):
    """Official Indian NSE/BSE/MCX historical & intraday market data via Zerodha Kite Connect API.

    Note: Per SEBI's retail algorithmic trading framework, access tokens must be obtained via the
    account holder's daily OAuth/2FA login and used from a broker-whitelisted static IP for order execution.
    This adapter is read-only for market intelligence & analysis.
    """

    name = "zerodha_kite"

    def __init__(
        self,
        api_key: str,
        access_token: str,
        instrument_token_map: dict[str, int] | None = None,
        timeout: int = 15,
    ) -> None:
        if not api_key or not access_token:
            raise ValueError("KITE_API_KEY and KITE_ACCESS_TOKEN are required for ZerodhaKiteProvider.")
        self.api_key = api_key
        self.access_token = access_token
        self.timeout = timeout
        self.instrument_token_map = instrument_token_map or {}
        self._headers = {
            "X-Kite-Version": "3",
            "Authorization": f"token {self.api_key}:{self.access_token}",
        }

    def _resolve_token(self, symbol: str) -> int:
        clean = symbol.replace(".NS", "").replace(".BO", "")
        if clean in self.instrument_token_map:
            return self.instrument_token_map[clean]
        if not self.instrument_token_map:
            resp = requests.get(
                "https://api.kite.trade/instruments/NSE",
                headers=self._headers,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            lines = resp.text.splitlines()
            if len(lines) > 1:
                header = lines[0].split(",")
                idx_tok = header.index("instrument_token")
                idx_sym = header.index("tradingsymbol")
                for line in lines[1:]:
                    parts = line.split(",")
                    if len(parts) > max(idx_tok, idx_sym):
                        self.instrument_token_map[parts[idx_sym].strip('"')] = int(parts[idx_tok])
        if clean not in self.instrument_token_map:
            raise KeyError(f"NSE instrument token not found in Kite for '{symbol}'.")
        return self.instrument_token_map[clean]

    @staticmethod
    def _kite_interval(interval: str) -> str:
        mapping = {
            "1m": "minute",
            "5m": "5minute",
            "15m": "15minute",
            "30m": "30minute",
            "1h": "60minute",
            "1d": "day",
        }
        return mapping.get(interval, "day")

    @staticmethod
    def _period_to_days(period: str) -> int:
        if period.endswith("d"):
            return int(period[:-1])
        if period.endswith("mo"):
            return int(period[:-2]) * 30
        if period.endswith("y"):
            return int(period[:-1]) * 365
        return 365

    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        period: str = "2y",
    ) -> pd.DataFrame:
        token = self._resolve_token(symbol)
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(days=self._period_to_days(period))
        url = f"https://api.kite.trade/instruments/historical/{token}/{self._kite_interval(interval)}"
        resp = requests.get(
            url,
            headers=self._headers,
            params={
                "from": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "to": end_dt.strftime("%Y-%m-%d %H:%M:%S"),
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        candles = resp.json().get("data", {}).get("candles") or []
        if not candles:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

        df = pd.DataFrame(
            {
                "open": [c[1] for c in candles],
                "high": [c[2] for c in candles],
                "low": [c[3] for c in candles],
                "close": [c[4] for c in candles],
                "volume": [c[5] for c in candles],
            },
            index=pd.to_datetime([c[0] for c in candles], utc=True),
        )
        return df.sort_index()
