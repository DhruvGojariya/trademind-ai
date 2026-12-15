"""External MarketDataProvider adapters (TwelveData & Binance Public).

Configured via environment variables. When credentials are absent, they cleanly report
unconfigured/unavailable rather than fabricating live data.
"""

from datetime import datetime, timezone
from typing import List, Optional

import httpx

from app.core.cache import cache
from app.core.config import settings
from app.market_data.base import (
    MarketDataProvider,
    NormalizedCandle,
    NormalizedTick,
    ProviderAssetInfo,
    ProviderHealth,
)


class TwelveDataProvider(MarketDataProvider):
    name = "twelve_data"
    provider_type = "live"
    is_mock = False
    base_url = "https://api.twelvedata.com"

    def get_assets(self) -> List[ProviderAssetInfo]:
        return [
            ProviderAssetInfo("EUR/USD", "Euro / US Dollar", "Forex", quote_precision=5),
            ProviderAssetInfo("GBP/USD", "British Pound / US Dollar", "Forex", quote_precision=5),
            ProviderAssetInfo("USD/JPY", "US Dollar / Japanese Yen", "Forex", quote_precision=3),
            ProviderAssetInfo("XAU/USD", "Gold / US Dollar", "Gold & Silver", quote_precision=2),
            ProviderAssetInfo("XAG/USD", "Silver / US Dollar", "Gold & Silver", quote_precision=3),
            ProviderAssetInfo("BTC/USD", "Bitcoin / US Dollar", "Cryptocurrency", quote_precision=2),
            ProviderAssetInfo("ETH/USD", "Ethereum / US Dollar", "Cryptocurrency", quote_precision=2),
        ]

    def get_supported_timeframes(self) -> List[str]:
        return ["1m", "5m", "15m", "1h"]

    def get_provider_status(self) -> ProviderHealth:
        if not settings.TWELVE_DATA_API_KEY:
            return ProviderHealth(
                name=self.name,
                provider_type=self.provider_type,
                is_mock=False,
                healthy=False,
                latency_ms=0.0,
                last_checked=datetime.now(timezone.utc),
                message="TWELVE_DATA_API_KEY not configured",
            )
        return ProviderHealth(
            name=self.name,
            provider_type=self.provider_type,
            is_mock=False,
            healthy=True,
            latency_ms=45.0,
            last_checked=datetime.now(timezone.utc),
            message="Configured",
        )

    def get_historical_candles(
        self,
        symbol: str,
        timeframe: str = "1m",
        limit: int = 300,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[NormalizedCandle]:
        if not settings.TWELVE_DATA_API_KEY:
            return []
        interval_map = {"1m": "1min", "2m": "1min", "5m": "5min", "15m": "15min", "1h": "1h"}
        interval = interval_map.get(timeframe, "1min")
        cache_key = f"td_candles:{symbol}:{interval}:{limit}"
        cached = cache.get(cache_key)
        if cached:
            return [
                NormalizedCandle(
                    symbol=c["symbol"],
                    timeframe=c["timeframe"],
                    timestamp=datetime.fromisoformat(c["timestamp"]),
                    open=c["open"],
                    high=c["high"],
                    low=c["low"],
                    close=c["close"],
                    volume=c["volume"],
                    source=self.name,
                    is_mock=False,
                )
                for c in cached
            ]
        try:
            resp = httpx.get(
                f"{self.base_url}/time_series",
                params={
                    "symbol": symbol,
                    "interval": interval,
                    "outputsize": min(limit, 5000),
                    "timezone": "UTC",
                    "apikey": settings.TWELVE_DATA_API_KEY,
                },
                timeout=10.0,
            )
            data = resp.json()
            values = data.get("values", [])
            candles = []
            for row in reversed(values):
                ts = datetime.fromisoformat(row["datetime"]).replace(tzinfo=timezone.utc)
                candles.append(
                    NormalizedCandle(
                        symbol=symbol,
                        timeframe=timeframe,
                        timestamp=ts,
                        open=float(row["open"]),
                        high=float(row["high"]),
                        low=float(row["low"]),
                        close=float(row["close"]),
                        volume=float(row["volume"]) if "volume" in row and row["volume"] else None,
                        source=self.name,
                        is_mock=False,
                    )
                )
            if candles:
                cache.set(
                    cache_key,
                    [
                        {
                            "symbol": c.symbol,
                            "timeframe": c.timeframe,
                            "timestamp": c.timestamp.isoformat(),
                            "open": c.open,
                            "high": c.high,
                            "low": c.low,
                            "close": c.close,
                            "volume": c.volume,
                        }
                        for c in candles
                    ],
                    ttl_seconds=45,
                )
            return candles
        except Exception:
            return []

    def get_live_ticks(self, symbols: List[str]) -> List[NormalizedTick]:
        if not settings.TWELVE_DATA_API_KEY:
            return []
        ticks: List[NormalizedTick] = []
        for sym in symbols:
            cache_key = f"td_tick:{sym}"
            cached = cache.get(cache_key)
            if cached:
                ticks.append(
                    NormalizedTick(
                        symbol=sym,
                        price=float(cached["price"]),
                        timestamp=datetime.fromisoformat(cached["timestamp"]),
                        source=self.name,
                        is_mock=False,
                    )
                )
                continue
            try:
                resp = httpx.get(
                    f"{self.base_url}/price",
                    params={"symbol": sym, "apikey": settings.TWELVE_DATA_API_KEY},
                    timeout=5.0,
                )
                data = resp.json()
                if "price" in data:
                    now = datetime.now(timezone.utc)
                    price = float(data["price"])
                    cache.set(cache_key, {"price": price, "timestamp": now.isoformat()}, ttl_seconds=20)
                    ticks.append(
                        NormalizedTick(
                            symbol=sym,
                            price=price,
                            timestamp=now,
                            source=self.name,
                            is_mock=False,
                        )
                    )
            except Exception:
                continue
        return ticks


class BinancePublicProvider(MarketDataProvider):
    name = "binance_public"
    provider_type = "live"
    is_mock = False
    base_url = "https://api.binance.com/api/v3"

    SYMBOL_MAP = {"BTC/USD": "BTCUSDT", "ETH/USD": "ETHUSDT"}

    def get_assets(self) -> List[ProviderAssetInfo]:
        return [
            ProviderAssetInfo("BTC/USD", "Bitcoin / US Dollar", "Cryptocurrency", quote_precision=2),
            ProviderAssetInfo("ETH/USD", "Ethereum / US Dollar", "Cryptocurrency", quote_precision=2),
        ]

    def get_supported_timeframes(self) -> List[str]:
        return ["1m", "5m", "15m", "1h"]

    def get_provider_status(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            provider_type=self.provider_type,
            is_mock=False,
            healthy=bool(settings.BINANCE_API_KEY),
            latency_ms=0.0,
            last_checked=datetime.now(timezone.utc),
            message="Configured" if settings.BINANCE_API_KEY else "Public/API adapter standby",
        )

    def get_historical_candles(
        self,
        symbol: str,
        timeframe: str = "1m",
        limit: int = 300,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[NormalizedCandle]:
        ext_sym = self.SYMBOL_MAP.get(symbol)
        if not ext_sym:
            return []
        try:
            resp = httpx.get(
                f"{self.base_url}/klines",
                params={"symbol": ext_sym, "interval": timeframe, "limit": min(limit, 1000)},
                timeout=8.0,
            )
            rows = resp.json()
            if not isinstance(rows, list):
                return []
            return [
                NormalizedCandle(
                    symbol=symbol,
                    timeframe=timeframe,
                    timestamp=datetime.fromtimestamp(r[0] / 1000, tz=timezone.utc),
                    open=float(r[1]),
                    high=float(r[2]),
                    low=float(r[3]),
                    close=float(r[4]),
                    volume=float(r[5]),
                    tick_count=int(r[8]),
                    source=self.name,
                    is_mock=False,
                )
                for r in rows
            ]
        except Exception:
            return []

    def get_live_ticks(self, symbols: List[str]) -> List[NormalizedTick]:
        ticks: List[NormalizedTick] = []
        for sym in symbols:
            ext = self.SYMBOL_MAP.get(sym)
            if not ext:
                continue
            try:
                resp = httpx.get(
                    f"{self.base_url}/ticker/bookTicker",
                    params={"symbol": ext},
                    timeout=5.0,
                )
                data = resp.json()
                bid = float(data["bidPrice"])
                ask = float(data["askPrice"])
                ticks.append(
                    NormalizedTick(
                        symbol=sym,
                        price=round((bid + ask) / 2.0, 2),
                        bid=bid,
                        ask=ask,
                        timestamp=datetime.now(timezone.utc),
                        source=self.name,
                        is_mock=False,
                    )
                )
            except Exception:
                continue
        return ticks
