# Market Data Provider Integration Guide

TradeMind AI uses a provider-independent `MarketDataProvider` interface defined in `backend/app/market_data/base.py`.

## Required Interface Methods
- `get_assets()`
- `get_historical_candles(symbol, timeframe, limit, start_time, end_time)`
- `get_live_ticks(symbols)`
- `get_provider_status()`
- `get_supported_timeframes()`

## Included Adapters
1. **TwelveDataProvider (`twelve_data`)**: Activated when `TWELVE_DATA_API_KEY` is configured in `.env`.
2. **BinancePublicProvider (`binance_public`)**: Adapter for crypto spot pairs (`BTC/USD`, `ETH/USD`).
3. **MockMarketDataProvider (`mock_dev_provider`)**: Development/testing only. Every tick and candle is labeled `is_mock=True` and excluded from live performance metrics.

## OTC Asset Policy
OTC assets (`is_otc=True`) require an explicitly authorized matching data source. Standard forex or mock feeds are never substituted for OTC prices; unauthorized OTC assets automatically return `NO_TRADE`.
