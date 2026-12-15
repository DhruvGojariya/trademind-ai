"""Market data and technical analysis routes."""

from datetime import datetime, timezone
from typing import List, Optional
import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.candle_patterns.detector import detect_candlestick_patterns
from app.core.database import get_db
from app.market_data.pipeline import market_pipeline
from app.models import Asset
from app.schemas.market import (
    CandleOut,
    IndicatorResponse,
    LiveTickOut,
    PatternOut,
    ProviderStatusOut,
    TrendAnalysisOut,
)
from app.services.prediction_service import get_asset_candles
from app.technical_analysis.indicators import analyze_price_action, compute_all_indicators

router = APIRouter(tags=["Market & Analysis"])


@router.get("/market/status")
def get_market_status(db: Session = Depends(get_db)):
    statuses = market_pipeline.get_provider_statuses()
    return {
        "timestamp": datetime.now(timezone.utc),
        "providers": [
            ProviderStatusOut(
                name=s.name,
                provider_type=s.provider_type,
                is_mock=s.is_mock,
                is_active=True,
                health_status="healthy" if s.healthy else "standby",
                last_heartbeat=s.last_checked,
                error_message=None if s.healthy else s.message,
            )
            for s in statuses
        ],
    }


@router.get("/market/live", response_model=List[LiveTickOut])
def get_live_market(
    symbols: Optional[str] = Query(None, description="Comma-separated symbols"),
    db: Session = Depends(get_db),
):
    if symbols:
        req_syms = [s.strip() for s in symbols.split(",") if s.strip()]
        assets = db.query(Asset).filter(Asset.symbol.in_(req_syms)).all()
    else:
        assets = db.query(Asset).filter(Asset.is_active.is_(True), Asset.forecasting_enabled.is_(True)).all()

    ticks: List[LiveTickOut] = []
    for asset in assets:
        provider = market_pipeline.select_provider(asset.symbol, is_otc=asset.is_otc)
        if not provider:
            continue
        for t in provider.get_live_ticks([asset.symbol]):
            ticks.append(
                LiveTickOut(
                    symbol=t.symbol,
                    price=t.price,
                    bid=t.bid,
                    ask=t.ask,
                    volume=t.volume,
                    timestamp=t.timestamp,
                    source=t.source,
                    data_quality=t.data_quality,
                    is_mock=t.is_mock,
                )
            )
    return ticks


@router.get("/market/candles", response_model=List[CandleOut])
def get_candles(
    asset_id: int,
    timeframe: str = Query("1m", pattern="^(1m|2m|5m|15m|1h)$"),
    limit: int = Query(200, ge=20, le=1000),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    candles, _, _ = get_asset_candles(asset, timeframe=timeframe, limit=limit)
    return [
        CandleOut(
            timestamp=c.timestamp,
            open=c.open,
            high=c.high,
            low=c.low,
            close=c.close,
            volume=c.volume,
            tick_count=c.tick_count,
            data_quality=c.data_quality,
            is_mock=c.is_mock,
        )
        for c in candles
    ]


@router.get("/analysis/indicators", response_model=IndicatorResponse)
def get_indicators(
    asset_id: int,
    timeframe: str = Query("1m", pattern="^(1m|2m|5m|15m|1h)$"),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    candles, df, _ = get_asset_candles(asset, timeframe=timeframe, limit=250)
    if df.empty:
        raise HTTPException(status_code=404, detail="Market data unavailable for this asset")
    ind = compute_all_indicators(df)
    last = ind.iloc[-1]

    def clean(val):
        if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
            return None
        return round(float(val), 6)

    indicator_cols = [
        "ema_9", "ema_21", "ema_50", "ema_100", "ema_200",
        "rsi_14", "macd", "macd_signal", "macd_hist",
        "bb_upper", "bb_middle", "bb_lower", "bb_width",
        "atr_14", "adx", "plus_di", "minus_di",
        "stoch_k", "stoch_d", "stoch_rsi", "roc_10",
        "supertrend", "supertrend_dir", "hist_vol_20",
        "volume_sma_20", "obv",
    ]
    return IndicatorResponse(
        symbol=asset.symbol,
        timeframe=timeframe,
        timestamp=candles[-1].timestamp,
        is_mock_data=any(c.is_mock for c in candles),
        indicators={col: clean(last[col]) for col in indicator_cols if col in last},
    )


@router.get("/analysis/patterns", response_model=List[PatternOut])
def get_patterns(
    asset_id: int,
    timeframe: str = Query("1m", pattern="^(1m|2m|5m|15m|1h)$"),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    _, df, _ = get_asset_candles(asset, timeframe=timeframe, limit=150)
    if df.empty:
        return []
    patterns = detect_candlestick_patterns(df, lookback=80)
    return [PatternOut(**p) for p in patterns[:20]]


@router.get("/analysis/trend", response_model=TrendAnalysisOut)
def get_trend(
    asset_id: int,
    timeframe: str = Query("1m", pattern="^(1m|2m|5m|15m|1h)$"),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    _, df, _ = get_asset_candles(asset, timeframe=timeframe, limit=200)
    if df.empty:
        raise HTTPException(status_code=404, detail="Market data unavailable for this asset")
    pa = analyze_price_action(df)
    return TrendAnalysisOut(symbol=asset.symbol, timeframe=timeframe, **pa)
