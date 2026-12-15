"""Development-only MockMarketDataProvider.

Clearly labels every tick and candle with is_mock=True and source='mock_dev_provider'.
Never used in live performance reports or to fabricate OTC prices.
"""

import math
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

import numpy as np

from app.market_data.base import (
    MarketDataProvider,
    NormalizedCandle,
    NormalizedTick,
    ProviderAssetInfo,
    ProviderHealth,
)

MOCK_ASSET_CATALOG: Dict[str, Dict] = {
    "EUR/USD": {"name": "Euro / US Dollar", "category": "Forex", "base": 1.0845, "vol": 0.00045, "prec": 5, "spread": 0.00012, "has_vol": False},
    "GBP/USD": {"name": "British Pound / US Dollar", "category": "Forex", "base": 1.2680, "vol": 0.00055, "prec": 5, "spread": 0.00015, "has_vol": False},
    "USD/JPY": {"name": "US Dollar / Japanese Yen", "category": "Forex", "base": 151.40, "vol": 0.065, "prec": 3, "spread": 0.015, "has_vol": False},
    "XAU/USD": {"name": "Gold / US Dollar", "category": "Gold & Silver", "base": 2645.50, "vol": 1.65, "prec": 2, "spread": 0.35, "has_vol": True},
    "XAG/USD": {"name": "Silver / US Dollar", "category": "Gold & Silver", "base": 31.25, "vol": 0.045, "prec": 3, "spread": 0.02, "has_vol": True},
    "BTC/USD": {"name": "Bitcoin / US Dollar", "category": "Cryptocurrency", "base": 92450.0, "vol": 115.0, "prec": 2, "spread": 12.0, "has_vol": True},
    "ETH/USD": {"name": "Ethereum / US Dollar", "category": "Cryptocurrency", "base": 3320.0, "vol": 6.5, "prec": 2, "spread": 0.8, "has_vol": True},
    "WTI/USD": {"name": "WTI Crude Oil", "category": "Commodities", "base": 71.80, "vol": 0.14, "prec": 2, "spread": 0.04, "has_vol": True},
}


TIMEFRAME_MINUTES = {"1m": 1, "2m": 2, "5m": 5, "15m": 15, "1h": 60}


class MockMarketDataProvider(MarketDataProvider):
    name = "mock_dev_provider"
    provider_type = "mock"
    is_mock = True

    def get_assets(self) -> List[ProviderAssetInfo]:
        return [
            ProviderAssetInfo(
                symbol=sym,
                name=meta["name"],
                category=meta["category"],
                is_otc=False,
                quote_precision=meta["prec"],
                typical_spread=meta["spread"],
                is_authorized=True,
            )
            for sym, meta in MOCK_ASSET_CATALOG.items()
        ]

    def get_supported_timeframes(self) -> List[str]:
        return list(TIMEFRAME_MINUTES.keys())

    def get_provider_status(self) -> ProviderHealth:
        return ProviderHealth(
            name=self.name,
            provider_type=self.provider_type,
            is_mock=True,
            healthy=True,
            latency_ms=1.2,
            last_checked=datetime.now(timezone.utc),
            message="Development mock provider active (clearly labeled is_mock=True)",
        )

    def _align_timestamp(self, dt: datetime, minutes: int) -> datetime:
        dt = dt.astimezone(timezone.utc).replace(second=0, microsecond=0)
        floored_minute = (dt.minute // minutes) * minutes
        return dt.replace(minute=floored_minute)

    def get_historical_candles(
        self,
        symbol: str,
        timeframe: str = "1m",
        limit: int = 300,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[NormalizedCandle]:
        if symbol not in MOCK_ASSET_CATALOG:
            return []
        tf_min = TIMEFRAME_MINUTES.get(timeframe, 1)
        meta = MOCK_ASSET_CATALOG[symbol]
        end_dt = self._align_timestamp(end_time or datetime.now(timezone.utc), tf_min)

        # Deterministic regime-switching seeded series per symbol + timestamp bucket
        seed_base = sum(ord(c) for c in symbol) * 101 + tf_min
        rng = np.random.default_rng(seed_base)

        candles: List[NormalizedCandle] = []
        price = meta["base"]
        prec = meta["prec"]
        vol_scale = meta["vol"] * math.sqrt(tf_min)

        # Generate deterministic series anchored to start_ts
        start_dt = end_dt - timedelta(minutes=tf_min * (limit - 1))
        for i in range(limit):
            ts = start_dt + timedelta(minutes=tf_min * i)
            if start_time and ts < start_time:
                continue
            # Smooth regime wave + mean-reverting noise so ML features have learnable structure
            wave = math.sin(i / 18.0) * 0.35 + math.cos(i / 7.0) * 0.2
            drift = wave * vol_scale * 0.25
            shock = float(rng.normal(0.0, vol_scale))
            open_p = round(price, prec)
            close_p = round(max(meta["base"] * 0.5, open_p + drift + shock), prec)
            wick_up = abs(float(rng.normal(0.0, vol_scale * 0.45)))
            wick_dn = abs(float(rng.normal(0.0, vol_scale * 0.45)))
            high_p = round(max(open_p, close_p) + wick_up, prec)
            low_p = round(min(open_p, close_p) - wick_dn, prec)
            volume = round(abs(float(rng.normal(1200, 350))) * tf_min, 2) if meta["has_vol"] else None

            candles.append(
                NormalizedCandle(
                    symbol=symbol,
                    timeframe=timeframe,
                    timestamp=ts,
                    open=open_p,
                    high=high_p,
                    low=low_p,
                    close=close_p,
                    volume=volume,
                    tick_count=tf_min * 12,
                    source=self.name,
                    data_quality="valid",
                    is_mock=True,
                )
            )
            price = close_p

        return candles

    def get_live_ticks(self, symbols: List[str]) -> List[NormalizedTick]:
        now = datetime.now(timezone.utc)
        ticks: List[NormalizedTick] = []
        for sym in symbols:
            if sym not in MOCK_ASSET_CATALOG:
                continue
            meta = MOCK_ASSET_CATALOG[sym]
            candles = self.get_historical_candles(sym, timeframe="1m", limit=2)
            base_price = candles[-1].close if candles else meta["base"]
            # Small deterministic sub-second micro-oscillation
            micro = math.sin(now.timestamp() * 0.8 + len(sym)) * meta["vol"] * 0.15
            price = round(base_price + micro, meta["prec"])
            half_spread = meta["spread"] / 2.0
            ticks.append(
                NormalizedTick(
                    symbol=sym,
                    price=price,
                    bid=round(price - half_spread, meta["prec"]),
                    ask=round(price + half_spread, meta["prec"]),
                    volume=round(abs(math.cos(now.timestamp())) * 25.0, 2) if meta["has_vol"] else None,
                    timestamp=now,
                    source=self.name,
                    data_quality="valid",
                    is_mock=True,
                )
            )
        return ticks
