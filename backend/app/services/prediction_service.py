"""Core prediction, evaluation, and market-data orchestration service."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy.orm import Session

from app.core.cache import cache
from app.core.config import settings
from app.market_data.base import NormalizedCandle
from app.market_data.pipeline import market_pipeline
from app.models import (
    AIModel,
    Asset,
    ModelPrediction,
    ModelVersion,
    Notification,
    PredictionResult,
)
from app.prediction.decision_engine import decision_engine
from app.technical_analysis.indicators import analyze_price_action, compute_all_indicators
from app.candle_patterns.detector import detect_candlestick_patterns
from ml.inference.predictor import ModelPredictor

predictor = ModelPredictor(models_dir=settings.ML_MODELS_DIR)


def get_asset_candles(
    asset: Asset,
    timeframe: str = "1m",
    limit: int = 300,
) -> Tuple[List[NormalizedCandle], pd.DataFrame, Optional[str]]:
    provider = market_pipeline.select_provider(asset.symbol, is_otc=asset.is_otc)
    if not provider:
        return [], pd.DataFrame(), None

    cache_key = f"candles:{asset.symbol}:{timeframe}:{limit}"
    cached = cache.get(cache_key)
    if cached:
        candles = [
            NormalizedCandle(
                symbol=c["symbol"],
                timeframe=c["timeframe"],
                timestamp=datetime.fromisoformat(c["timestamp"]),
                open=c["open"],
                high=c["high"],
                low=c["low"],
                close=c["close"],
                volume=c["volume"],
                tick_count=c["tick_count"],
                source=c["source"],
                data_quality=c["data_quality"],
                is_mock=c["is_mock"],
            )
            for c in cached
        ]
    else:
        candles = provider.get_historical_candles(asset.symbol, timeframe=timeframe, limit=limit)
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
                        "tick_count": c.tick_count,
                        "source": c.source,
                        "data_quality": c.data_quality,
                        "is_mock": c.is_mock,
                    }
                    for c in candles
                ],
                ttl_seconds=15,
            )

    if not candles:
        return [], pd.DataFrame(), provider.name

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
    return candles, df, provider.name


def _aligned_candle_expiry(now: datetime, horizon_minutes: int) -> datetime:
    """Align forecast expiry to the current candlestick close boundary (e.g. :00 seconds)."""
    floored_min = (now.minute // horizon_minutes) * horizon_minutes
    candle_open = now.replace(minute=floored_min, second=0, microsecond=0)
    return candle_open + timedelta(minutes=horizon_minutes)


def generate_asset_prediction(
    db: Session,
    asset: Asset,
    horizon_minutes: int,
    algorithm: str = "xgboost",
) -> ModelPrediction:
    if horizon_minutes not in (1, 2, 5):
        raise ValueError("Supported prediction horizons are 1, 2, and 5 minutes")

    candles, df, provider_name = get_asset_candles(asset, timeframe="1m", limit=350)
    category_name = asset.category.name if asset.category else "Forex"
    now = datetime.now(timezone.utc)
    expiry_ts = _aligned_candle_expiry(now, horizon_minutes)

    if df.empty or provider_name is None:
        pred = ModelPrediction(
            asset_id=asset.id,
            horizon_minutes=horizon_minutes,
            direction="NO_TRADE",
            prob_up=0.0,
            prob_down=0.0,
            prob_tie=1.0,
            calibrated_confidence=0.0,
            reference_price=0.0,
            data_source=provider_name or "unavailable",
            data_quality="unavailable",
            is_mock_data=False,
            decision_reason="No authorized or reliable market data provider available",
            technical_summary={},
            prediction_timestamp=now,
            expiry_timestamp=expiry_ts,
        )
        db.add(pred)
        db.flush()
        db.add(PredictionResult(prediction_id=pred.id, outcome="NO_TRADE"))
        db.commit()
        db.refresh(pred)
        return pred

    is_fresh, freshness_msg = market_pipeline.validate_freshness(candles)
    ind_df = compute_all_indicators(df)
    last_row = ind_df.iloc[-1]
    provider_obj = market_pipeline.select_provider(asset.symbol, is_otc=asset.is_otc)
    live_ticks = provider_obj.get_live_ticks([asset.symbol]) if provider_obj else []
    ref_price = float(live_ticks[0].price) if live_ticks else float(last_row["close"])
    atr_pct = float(last_row["atr_14"]) / max(ref_price, 1e-9)

    pa = analyze_price_action(df)
    patterns = detect_candlestick_patterns(df, lookback=60)
    recent_pattern = patterns[0]["pattern_name"] if patterns else "None"

    ml_out = predictor.predict_latest(
        df=df,
        horizon_minutes=horizon_minutes,
        algorithm=algorithm,
        category=category_name,
        spread=asset.typical_spread,
    )

    decision = decision_engine.evaluate(
        is_fresh=is_fresh,
        freshness_message=freshness_msg,
        candle_count=len(df),
        forecasting_enabled=asset.forecasting_enabled,
        is_otc=asset.is_otc,
        has_authorized_provider=True,
        ml_result=ml_out,
        atr_pct=atr_pct,
    )

    # Ensure ModelVersion record exists
    ai_model = db.query(AIModel).filter(AIModel.name == f"{algorithm}_{horizon_minutes}m").first()
    mv_id = None
    if ai_model:
        mv = (
            db.query(ModelVersion)
            .filter(ModelVersion.model_id == ai_model.id, ModelVersion.version_tag == ml_out["model_version"])
            .first()
        )
        if not mv:
            mv = ModelVersion(
                model_id=ai_model.id,
                version_tag=ml_out["model_version"],
                artifact_path=f"{settings.ML_MODELS_DIR}/{algorithm}_h{horizon_minutes}.joblib",
                validation_metrics=ml_out.get("validation_metrics", {}),
                is_approved=True,
                is_production=True,
            )
            db.add(mv)
            db.flush()
        mv_id = mv.id

    tech_summary: Dict[str, Any] = {
        "trend": pa["trend"],
        "trend_strength": pa["strength"],
        "rsi_14": round(float(last_row["rsi_14"]), 2),
        "macd_hist": round(float(last_row["macd_hist"]), 6),
        "adx": round(float(last_row["adx"]), 2),
        "volatility_regime": pa["volatility_regime"],
        "recent_pattern": recent_pattern,
        "support_levels": pa["support_levels"][:2],
        "resistance_levels": pa["resistance_levels"][:2],
        "validation_accuracy": ml_out.get("validation_metrics", {}).get("out_of_sample_accuracy"),
    }

    is_mock = any(c.is_mock for c in candles)
    pred = ModelPrediction(
        asset_id=asset.id,
        model_version_id=mv_id,
        horizon_minutes=horizon_minutes,
        direction=decision.direction,
        prob_up=ml_out["prob_up"],
        prob_down=ml_out["prob_down"],
        prob_tie=ml_out["prob_tie"],
        calibrated_confidence=ml_out["calibrated_confidence"],
        reference_price=ref_price,
        data_source=provider_name,
        data_quality="fresh" if is_fresh else "stale",
        is_mock_data=is_mock,
        decision_reason=decision.reason,
        technical_summary=tech_summary,
        prediction_timestamp=now,
        expiry_timestamp=expiry_ts,
    )
    db.add(pred)
    db.flush()

    outcome = "NO_TRADE" if decision.direction == "NO_TRADE" else "PENDING"
    db.add(PredictionResult(prediction_id=pred.id, outcome=outcome))

    if decision.direction in ("UP", "DOWN"):
        db.add(
            Notification(
                category="prediction",
                title=f"{asset.symbol} {horizon_minutes}m Forecast: {decision.direction}",
                message=f"Calibrated probability {ml_out['calibrated_confidence']:.1%} at ref {ref_price}",
                severity="info",
            )
        )

    db.commit()
    db.refresh(pred)
    return pred


def evaluate_pending_predictions(db: Session) -> int:
    now = datetime.now(timezone.utc)
    pending = (
        db.query(ModelPrediction)
        .join(PredictionResult)
        .filter(PredictionResult.outcome == "PENDING", ModelPrediction.expiry_timestamp <= now)
        .all()
    )
    updated = 0
    for pred in pending:
        provider_obj = market_pipeline.select_provider(pred.asset.symbol, is_otc=pred.asset.is_otc)
        if not provider_obj:
            continue
        candles = provider_obj.get_historical_candles(pred.asset.symbol, timeframe="1m", limit=30)
        # Find candle closest to expiry_timestamp; if expiry is very recent, prefer live tick
        actual_price = None
        exp_utc = pred.expiry_timestamp.replace(tzinfo=timezone.utc) if pred.expiry_timestamp.tzinfo is None else pred.expiry_timestamp.astimezone(timezone.utc)
        if abs((now - exp_utc).total_seconds()) <= 90:
            ticks = provider_obj.get_live_ticks([pred.asset.symbol])
            if ticks:
                actual_price = float(ticks[0].price)
        if actual_price is None and candles:
            # Candle that closes AT exp_utc has open timestamp (exp_utc - 1m)
            target_open = exp_utc - timedelta(minutes=1)
            matching = [c for c in candles if c.timestamp == target_open]
            if not matching:
                matching = [c for c in candles if c.timestamp >= exp_utc]
            actual_price = float(matching[0].close) if matching else float(candles[-1].close)
        if actual_price is None:
            continue

        diff = actual_price - pred.reference_price
        prec_eps = 10 ** (-(pred.asset.quote_precision + 1))

        if abs(diff) <= prec_eps:
            actual_dir = "TIE"
            outcome = "TIE"
        elif diff > 0:
            actual_dir = "UP"
            outcome = "CORRECT" if pred.direction == "UP" else "INCORRECT"
        else:
            actual_dir = "DOWN"
            outcome = "CORRECT" if pred.direction == "DOWN" else "INCORRECT"

        pred.result.actual_expiry_price = actual_price
        pred.result.actual_direction = actual_dir
        pred.result.outcome = outcome
        pred.result.evaluated_at = now
        updated += 1

    if updated:
        db.commit()
    return updated
