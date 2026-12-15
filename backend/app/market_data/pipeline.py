"""Market data ingestion pipeline: deduplication, aggregation, gap detection, and freshness."""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from app.core.config import settings
from app.market_data.adapters import BinancePublicProvider, TwelveDataProvider
from app.market_data.base import (
    MarketDataProvider,
    NormalizedCandle,
    NormalizedTick,
    ProviderHealth,
)
from app.market_data.mock_provider import MockMarketDataProvider, TIMEFRAME_MINUTES


class MarketDataPipeline:
    """Orchestrates provider selection, tick normalization, candle aggregation, and quality checks."""

    def __init__(self) -> None:
        self.providers: Dict[str, MarketDataProvider] = {
            "twelve_data": TwelveDataProvider(),
            "binance_public": BinancePublicProvider(),
        }
        if settings.ENABLE_MOCK_PROVIDER:
            self.providers["mock_dev_provider"] = MockMarketDataProvider()

    def get_provider_statuses(self) -> List[ProviderHealth]:
        return [p.get_provider_status() for p in self.providers.values()]

    def select_provider(self, symbol: str, is_otc: bool = False) -> Optional[MarketDataProvider]:
        if is_otc:
            # Never silently substitute standard forex/mock data for OTC assets
            return None
        for name in ("twelve_data", "binance_public"):
            provider = self.providers.get(name)
            if provider and provider.get_provider_status().healthy:
                if any(a.symbol == symbol for a in provider.get_assets()):
                    return provider
        if settings.ENABLE_MOCK_PROVIDER and "mock_dev_provider" in self.providers:
            mock = self.providers["mock_dev_provider"]
            if any(a.symbol == symbol for a in mock.get_assets()):
                return mock
        return None

    @staticmethod
    def deduplicate_ticks(ticks: List[NormalizedTick]) -> List[NormalizedTick]:
        seen = set()
        unique: List[NormalizedTick] = []
        for t in ticks:
            key = (t.symbol, t.timestamp.astimezone(timezone.utc).isoformat(), t.price)
            if key not in seen:
                seen.add(key)
                unique.append(t)
        return unique

    @staticmethod
    def aggregate_ticks_to_candles(
        ticks: List[NormalizedTick],
        timeframe: str = "1m",
    ) -> List[NormalizedCandle]:
        """Aggregate normalized ticks into aligned OHLCV candles (1m, 2m, 5m)."""
        tf_min = TIMEFRAME_MINUTES.get(timeframe, 1)
        clean_ticks = sorted(
            MarketDataPipeline.deduplicate_ticks(ticks),
            key=lambda x: x.timestamp,
        )
        buckets: Dict[Tuple[str, datetime], List[NormalizedTick]] = {}
        for t in clean_ticks:
            ts_utc = t.timestamp.astimezone(timezone.utc).replace(second=0, microsecond=0)
            aligned_min = (ts_utc.minute // tf_min) * tf_min
            bucket_ts = ts_utc.replace(minute=aligned_min)
            buckets.setdefault((t.symbol, bucket_ts), []).append(t)

        candles: List[NormalizedCandle] = []
        for (symbol, bucket_ts), group in sorted(buckets.items(), key=lambda x: x[0][1]):
            prices = [g.price for g in group]
            vols = [g.volume for g in group if g.volume is not None]
            candles.append(
                NormalizedCandle(
                    symbol=symbol,
                    timeframe=timeframe,
                    timestamp=bucket_ts,
                    open=prices[0],
                    high=max(prices),
                    low=min(prices),
                    close=prices[-1],
                    volume=round(sum(vols), 4) if vols else None,
                    tick_count=len(group),
                    source=group[0].source,
                    data_quality="valid",
                    is_mock=any(g.is_mock for g in group),
                )
            )
        return candles

    @staticmethod
    def aggregate_1m_to_higher_tf(
        candles_1m: List[NormalizedCandle],
        target_tf: str,
    ) -> List[NormalizedCandle]:
        """Aggregate 1m candles into 2m or 5m candles with strict alignment."""
        tf_min = TIMEFRAME_MINUTES.get(target_tf, 1)
        if tf_min == 1:
            return candles_1m
        buckets: Dict[datetime, List[NormalizedCandle]] = {}
        for c in sorted(candles_1m, key=lambda x: x.timestamp):
            ts_utc = c.timestamp.astimezone(timezone.utc).replace(second=0, microsecond=0)
            bucket_ts = ts_utc.replace(minute=(ts_utc.minute // tf_min) * tf_min)
            buckets.setdefault(bucket_ts, []).append(c)

        result: List[NormalizedCandle] = []
        for bucket_ts, group in sorted(buckets.items()):
            vols = [g.volume for g in group if g.volume is not None]
            result.append(
                NormalizedCandle(
                    symbol=group[0].symbol,
                    timeframe=target_tf,
                    timestamp=bucket_ts,
                    open=group[0].open,
                    high=max(g.high for g in group),
                    low=min(g.low for g in group),
                    close=group[-1].close,
                    volume=round(sum(vols), 4) if vols else None,
                    tick_count=sum(g.tick_count for g in group),
                    source=group[0].source,
                    data_quality="complete" if len(group) == tf_min else "partial",
                    is_mock=any(g.is_mock for g in group),
                )
            )
        return result

    @staticmethod
    def detect_missing_candles(candles: List[NormalizedCandle], timeframe: str) -> List[datetime]:
        if len(candles) < 2:
            return []
        tf_min = TIMEFRAME_MINUTES.get(timeframe, 1)
        step = timedelta(minutes=tf_min)
        sorted_c = sorted(candles, key=lambda x: x.timestamp)
        missing: List[datetime] = []
        for prev, curr in zip(sorted_c, sorted_c[1:]):
            expected = prev.timestamp + step
            while expected < curr.timestamp:
                missing.append(expected)
                expected += step
        return missing

    @staticmethod
    def validate_freshness(
        candles: List[NormalizedCandle],
        max_delay_seconds: int = settings.MAX_FEED_DELAY_SECONDS,
    ) -> Tuple[bool, str]:
        if not candles:
            return False, "No candles available"
        latest_ts = max(c.timestamp for c in candles).astimezone(timezone.utc)
        age_seconds = (datetime.now(timezone.utc) - latest_ts).total_seconds()
        if age_seconds > max_delay_seconds:
            return False, f"Stale market data ({int(age_seconds)}s old)"
        return True, "fresh"


market_pipeline = MarketDataPipeline()
