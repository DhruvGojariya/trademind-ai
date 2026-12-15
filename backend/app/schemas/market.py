"""Market data, asset, and technical analysis schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AssetCategoryOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str

    model_config = {"from_attributes": True}


class AssetOut(BaseModel):
    id: int
    symbol: str
    name: str
    category_id: int
    category_name: Optional[str] = None
    is_otc: bool
    is_active: bool
    forecasting_enabled: bool
    quote_precision: int
    typical_spread: float
    supported_horizons: List[int]
    market_status: str

    model_config = {"from_attributes": True}


class CandleOut(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None
    tick_count: int = 0
    data_quality: str = "valid"
    is_mock: bool = False


class LiveTickOut(BaseModel):
    symbol: str
    price: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    volume: Optional[float] = None
    timestamp: datetime
    source: str
    data_quality: str
    is_mock: bool


class ProviderStatusOut(BaseModel):
    name: str
    provider_type: str
    is_mock: bool
    is_active: bool
    health_status: str
    last_heartbeat: Optional[datetime] = None
    error_message: Optional[str] = None


class IndicatorResponse(BaseModel):
    symbol: str
    timeframe: str
    timestamp: datetime
    is_mock_data: bool
    indicators: Dict[str, Any]


class PatternOut(BaseModel):
    pattern_name: str
    direction: str
    timestamp: datetime
    body_ratio: float
    upper_wick_ratio: float
    lower_wick_ratio: float
    strength_score: float
    confirmation_status: str
    historical_win_rate: Optional[float] = None
    occurrences: int = 0


class TrendAnalysisOut(BaseModel):
    symbol: str
    timeframe: str
    trend: str
    strength: float
    support_levels: List[float]
    resistance_levels: List[float]
    price_action_signals: List[str]
    volatility_regime: str
