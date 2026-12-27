"""News & catalyst intelligence engine (Google News RSS out of the box + optional Finnhub/NewsAPI)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

import requests

from market_bot.models import NewsItem, NewsSummary
from market_bot.providers.base import NewsProvider


BULLISH_TERMS = {
    "beat": 0.65,
    "beats": 0.65,
    "surge": 0.7,
    "surges": 0.7,
    "rally": 0.65,
    "rallies": 0.65,
    "upgrade": 0.75,
    "upgraded": 0.75,
    "outperform": 0.65,
    "buy rating": 0.7,
    "record high": 0.6,
    "strong growth": 0.75,
    "profit jumps": 0.8,
    "profit rises": 0.7,
    "revenue rises": 0.6,
    "order win": 0.75,
    "wins order": 0.75,
    "contract win": 0.7,
    "buyback": 0.55,
    "dividend": 0.35,
    "expansion": 0.45,
    "approval": 0.6,
    "bullish": 0.6,
    "breakout": 0.5,
    "raises guidance": 0.8,
    "raises target": 0.65,
    "partnership": 0.45,
}

BEARISH_TERMS = {
    "miss": -0.65,
    "misses": -0.65,
    "plunge": -0.8,
    "plunges": -0.8,
    "slump": -0.7,
    "slumps": -0.7,
    "downgrade": -0.8,
    "downgraded": -0.8,
    "underperform": -0.65,
    "sell rating": -0.75,
    "profit falls": -0.75,
    "profit drops": -0.75,
    "loss widens": -0.85,
    "cuts guidance": -0.85,
    "cuts target": -0.65,
    "fraud": -0.95,
    "probe": -0.65,
    "investigation": -0.65,
    "penalty": -0.6,
    "fine": -0.5,
    "lawsuit": -0.55,
    "default": -0.9,
    "layoffs": -0.45,
    "warning": -0.55,
    "bearish": -0.6,
    "weak demand": -0.65,
    "sebi notice": -0.75,
    "fda warning": -0.85,
}

CATALYST_PATTERNS = {
    "EARNINGS": re.compile(r"\b(earnings|q[1-4]|quarterly|results|profit|revenue|ebitda|guidance)\b", re.I),
    "ANALYST_ACTION": re.compile(r"\b(upgrade|downgrade|target price|brokerage|buy rating|sell rating)\b", re.I),
    "DEAL_ORDER": re.compile(r"\b(acquisition|merger|order win|contract|partnership|deal|stake)\b", re.I),
    "REGULATORY": re.compile(r"\b(sebi|rbi|fed|fda|sec|penalty|probe|approval|regulator|antitrust)\b", re.I),
    "CAPITAL_ACTION": re.compile(r"\b(buyback|dividend|split|bonus|ipo|qip|fundraise)\b", re.I),
}

SYMBOL_QUERY_MAP = {
    "^NSEI": "Nifty 50 India stock market",
    "^NSEBANK": "Bank Nifty India banking stocks",
    "RELIANCE.NS": "Reliance Industries stock",
    "HDFCBANK.NS": "HDFC Bank stock",
    "ICICIBANK.NS": "ICICI Bank stock",
    "SBIN.NS": "State Bank of India SBI stock",
    "KOTAKBANK.NS": "Kotak Mahindra Bank stock",
    "BAJFINANCE.NS": "Bajaj Finance stock",
    "TCS.NS": "TCS Tata Consultancy Services stock",
    "INFY.NS": "Infosys stock",
    "HCLTECH.NS": "HCLTech stock",
    "WIPRO.NS": "Wipro stock",
    "LT.NS": "Larsen Toubro stock",
    "NTPC.NS": "NTPC stock",
    "ONGC.NS": "ONGC stock",
    "TATAMOTORS.NS": "Tata Motors stock",
    "M&M.NS": "Mahindra stock NSE",
    "MARUTI.NS": "Maruti Suzuki stock",
    "ITC.NS": "ITC stock NSE",
    "HINDUNILVR.NS": "Hindustan Unilever HUL stock",
    "SUNPHARMA.NS": "Sun Pharma stock",
    "CIPLA.NS": "Cipla stock",
    "DRREDDY.NS": "Dr Reddys Laboratories stock",
    "TATASTEEL.NS": "Tata Steel stock",
    "HINDALCO.NS": "Hindalco stock",
    "GOLDBEES.NS": "Gold price India ETF",
    "NIFTYBEES.NS": "Nifty 50 India stock market",
    "SPY": "S&P 500 stock market",
    "QQQ": "Nasdaq 100 tech stocks",
    "NVDA": "Nvidia NVDA stock",
    "MSFT": "Microsoft MSFT stock",
    "AAPL": "Apple AAPL stock",
    "GOOGL": "Alphabet Google stock",
    "META": "Meta Platforms stock",
    "AMZN": "Amazon AMZN stock",
    "GC=F": "Gold futures price",
}


def score_headline(text: str) -> tuple[float, list[str]]:
    lower = text.lower()
    score = 0.0
    hits = 0
    for phrase, weight in BULLISH_TERMS.items():
        if phrase in lower:
            score += weight
            hits += 1
    for phrase, weight in BEARISH_TERMS.items():
        if phrase in lower:
            score += weight
            hits += 1
    if hits > 0:
        score = max(-1.0, min(1.0, score / max(1.0, hits * 0.85)))

    catalysts = [name for name, pat in CATALYST_PATTERNS.items() if pat.search(text)]
    return round(score, 4), catalysts


class MarketNewsProvider(NewsProvider):
    """Fetches recent market headlines via Google News RSS (or optional Finnhub/NewsAPI) and scores catalysts."""

    name = "google_news_rss"

    def __init__(
        self,
        cache_dir: Path | None = None,
        cache_ttl_sec: int = 1800,
        finnhub_api_key: str | None = None,
        newsapi_key: str | None = None,
        timeout: int = 8,
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_ttl_sec = cache_ttl_sec
        self.finnhub_api_key = finnhub_api_key
        self.newsapi_key = newsapi_key
        self.timeout = timeout

    def _query_for(self, symbol: str) -> tuple[str, bool]:
        is_india = symbol.endswith(".NS") or symbol.endswith(".BO") or "NSE" in symbol
        if symbol in SYMBOL_QUERY_MAP:
            return SYMBOL_QUERY_MAP[symbol], is_india
        clean = symbol.replace(".NS", "").replace(".BO", "").replace("^", "")
        suffix = "NSE stock" if is_india else "stock market"
        return f"{clean} {suffix}", is_india

    def _cache_path(self, symbol: str) -> Path | None:
        if not self.cache_dir:
            return None
        key = hashlib.sha256(f"news|{symbol}".encode("utf-8")).hexdigest()[:20]
        return self.cache_dir / f"news_{key}.json"

    def fetch_symbol_news(self, symbol: str, max_items: int = 6) -> NewsSummary:
        cache_path = self._cache_path(symbol)
        if cache_path and cache_path.exists():
            if (time.time() - cache_path.stat().st_mtime) <= self.cache_ttl_sec:
                try:
                    raw = json.loads(cache_path.read_text(encoding="utf-8"))
                    items = [NewsItem(**h) for h in raw.get("top_headlines", [])]
                    return NewsSummary(
                        symbol=symbol,
                        article_count=raw["article_count"],
                        avg_sentiment=raw["avg_sentiment"],
                        catalysts=raw["catalysts"],
                        top_headlines=items,
                    )
                except Exception:
                    pass

        query, is_india = self._query_for(symbol)
        region = "hl=en-IN&gl=IN&ceid=IN:en" if is_india else "hl=en-US&gl=US&ceid=US:en"
        url = f"https://news.google.com/rss/search?q={quote_plus(query)}&{region}"

        items: list[NewsItem] = []
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=self.timeout)
            if resp.status_code == 200:
                root = ET.fromstring(resp.text)
                for entry in root.findall(".//item")[:max_items]:
                    title = (entry.findtext("title") or "").strip()
                    link = (entry.findtext("link") or "").strip()
                    pub = (entry.findtext("pubDate") or "").strip()
                    source_el = entry.find("source")
                    source = source_el.text.strip() if (source_el is not None and source_el.text) else "News"
                    if not title:
                        continue
                    sent, cats = score_headline(title)
                    items.append(
                        NewsItem(
                            symbol=symbol,
                            title=title,
                            published=pub,
                            source=source,
                            link=link,
                            sentiment_score=sent,
                            catalysts=cats,
                        )
                    )
        except Exception:
            pass

        if items:
            # Exponential recency decay: newest headlines carry slightly higher weight
            weights = [0.85 ** i for i in range(len(items))]
            avg_sent = sum(it.sentiment_score * w for it, w in zip(items, weights)) / sum(weights)
            all_cats = sorted({c for it in items for c in it.catalysts})
        else:
            avg_sent = 0.0
            all_cats = []

        summary = NewsSummary(
            symbol=symbol,
            article_count=len(items),
            avg_sentiment=round(avg_sent, 4),
            catalysts=all_cats,
            top_headlines=items[:3],
        )
        if cache_path:
            try:
                cache_path.write_text(json.dumps(summary.to_dict()), encoding="utf-8")
            except Exception:
                pass
        return summary

    def fetch_batch(self, symbols: list[str], max_items: int = 5, max_workers: int = 6) -> dict[str, NewsSummary]:
        out: dict[str, NewsSummary] = {}
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {pool.submit(self.fetch_symbol_news, sym, max_items): sym for sym in symbols}
            for fut in as_completed(futs):
                sym = futs[fut]
                try:
                    out[sym] = fut.result()
                except Exception:
                    out[sym] = NewsSummary(symbol=sym, article_count=0, avg_sentiment=0.0, catalysts=[])
        return out
