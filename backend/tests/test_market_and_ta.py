"""Market data pipeline, technical analysis, and pattern recognition tests."""

from datetime import datetime, timedelta, timezone
import pandas as pd

from app.candle_patterns.detector import detect_candlestick_patterns
from app.market_data.base import NormalizedTick
from app.market_data.mock_provider import MockMarketDataProvider
from app.market_data.pipeline import MarketDataPipeline
from app.technical_analysis.indicators import analyze_price_action, compute_all_indicators


def test_tick_deduplication_and_candle_aggregation():
    base_ts = datetime(2026, 1, 15, 10, 0, 5, tzinfo=timezone.utc)
    ticks = [
        NormalizedTick("EUR/USD", 1.0800, base_ts, "mock_dev_provider", is_mock=True),
        NormalizedTick("EUR/USD", 1.0800, base_ts, "mock_dev_provider", is_mock=True),  # duplicate
        NormalizedTick("EUR/USD", 1.0815, base_ts + timedelta(seconds=20), "mock_dev_provider", is_mock=True),
        NormalizedTick("EUR/USD", 1.0795, base_ts + timedelta(seconds=40), "mock_dev_provider", is_mock=True),
        NormalizedTick("EUR/USD", 1.0810, base_ts + timedelta(minutes=1, seconds=10), "mock_dev_provider", is_mock=True),
    ]
    deduped = MarketDataPipeline.deduplicate_ticks(ticks)
    assert len(deduped) == 4

    c1m = MarketDataPipeline.aggregate_ticks_to_candles(deduped, timeframe="1m")
    assert len(c1m) == 2
    assert c1m[0].open == 1.0800
    assert c1m[0].high == 1.0815
    assert c1m[0].low == 1.0795
    assert c1m[0].close == 1.0795  # 3rd tick in minute 0

    c2m = MarketDataPipeline.aggregate_1m_to_higher_tf(c1m, "2m")
    assert len(c2m) == 1
    assert c2m[0].close == 1.0810


def test_technical_indicators_and_patterns():
    provider = MockMarketDataProvider()
    candles = provider.get_historical_candles("BTC/USD", timeframe="1m", limit=220)
    assert len(candles) == 220
    assert all(c.is_mock for c in candles)

    df = pd.DataFrame(
        [
            {
                "timestamp": c.timestamp,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
            }
            for c in candles
        ]
    )
    ind = compute_all_indicators(df)
    for col in ("ema_9", "ema_21", "ema_50", "ema_200", "rsi_14", "macd", "bb_upper", "atr_14", "adx", "supertrend"):
        assert col in ind.columns
        assert ind[col].notna().all()

    assert 0.0 <= float(ind["rsi_14"].iloc[-1]) <= 100.0
    pa = analyze_price_action(df)
    assert pa["trend"] in ("bullish", "bearish", "ranging", "neutral")

    patterns = detect_candlestick_patterns(df, lookback=80)
    assert isinstance(patterns, list)
