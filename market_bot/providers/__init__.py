"""Provider factory resolving free or configured paid data sources."""

from __future__ import annotations

from market_bot.config import BotConfig
from market_bot.providers.base import MarketDataProvider
from market_bot.providers.news import MarketNewsProvider
from market_bot.providers.premium import PolygonMarketProvider, ZerodhaKiteProvider
from market_bot.providers.yahoo import YahooMarketProvider


def build_market_provider(config: BotConfig) -> MarketDataProvider:
    cache_dir = config.data_dir / "cache"
    if config.provider == "polygon" and config.polygon_api_key:
        return PolygonMarketProvider(api_key=config.polygon_api_key)
    if config.provider == "kite" and config.kite_api_key and config.kite_access_token:
        return ZerodhaKiteProvider(
            api_key=config.kite_api_key,
            access_token=config.kite_access_token,
        )
    return YahooMarketProvider(cache_dir=cache_dir)


def build_news_provider(config: BotConfig) -> MarketNewsProvider:
    return MarketNewsProvider(
        cache_dir=config.data_dir / "cache",
        finnhub_api_key=config.finnhub_api_key,
        newsapi_key=config.newsapi_key,
    )
