"""Provider-independent MarketDataProvider interface and normalized DTOs."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class ProviderAssetInfo:
    symbol: str
    name: str
    category: str
    is_otc: bool = False
    quote_precision: int = 5
    typical_spread: float = 0.0002
    is_authorized: bool = True


@dataclass
class NormalizedTick:
    symbol: str
    price: float
    timestamp: datetime
    source: str
    bid: Optional[float] = None
    ask: Optional[float] = None
    volume: Optional[float] = None
    data_quality: str = "valid"
    is_mock: bool = False


@dataclass
class NormalizedCandle:
    symbol: str
    timeframe: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None
    tick_count: int = 0
    source: str = ""
    data_quality: str = "valid"
    is_mock: bool = False


@dataclass
class ProviderHealth:
    name: str
    provider_type: str
    is_mock: bool
    healthy: bool
    latency_ms: float
    last_checked: datetime
    message: str = "OK"


class MarketDataProvider(ABC):
    """Abstract interface that all market data adapters must implement."""

    name: str
    provider_type: str
    is_mock: bool = False

    @abstractmethod
    def get_assets(self) -> List[ProviderAssetInfo]:
        """Return assets supported by this provider."""

    @abstractmethod
    def get_historical_candles(
        self,
        symbol: str,
        timeframe: str = "1m",
        limit: int = 300,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[NormalizedCandle]:
        """Fetch historical OHLCV candles."""

    @abstractmethod
    def get_live_ticks(self, symbols: List[str]) -> List[NormalizedTick]:
        """Fetch latest tick quotes for requested symbols."""

    @abstractmethod
    def get_provider_status(self) -> ProviderHealth:
        """Check connection and feed health."""

    @abstractmethod
    def get_supported_timeframes(self) -> List[str]:
        """Return supported timeframe strings (e.g. ['1m', '2m', '5m', '15m', '1h'])."""
