"""Abstract interfaces for market data and news providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
import pandas as pd

from market_bot.models import NewsSummary


class MarketDataProvider(ABC):
    """Standard interface for historical and intraday OHLCV market data."""

    name: str = "base"

    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        period: str = "2y",
    ) -> pd.DataFrame:
        """Return a DataFrame indexed by UTC timestamp with columns: open, high, low, close, volume."""

    def fetch_batch(
        self,
        symbols: list[str],
        interval: str = "1d",
        period: str = "2y",
    ) -> dict[str, pd.DataFrame]:
        """Fetch OHLCV data for multiple symbols; subclasses may parallelize."""
        results: dict[str, pd.DataFrame] = {}
        for sym in symbols:
            try:
                df = self.fetch_ohlcv(sym, interval=interval, period=period)
                if df is not None and not df.empty:
                    results[sym] = df
            except Exception:
                continue
        return results


class NewsProvider(ABC):
    """Standard interface for market news and catalyst extraction."""

    name: str = "base_news"

    @abstractmethod
    def fetch_symbol_news(self, symbol: str, max_items: int = 8) -> NewsSummary:
        """Fetch and score recent headlines for a symbol."""
