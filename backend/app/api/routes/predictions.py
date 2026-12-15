"""Prediction, Performance Analytics, and Backtesting routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.backtesting.engine import run_walk_forward_backtest
from app.core.database import get_db
from app.models import (
    Asset,
    BacktestResult,
    BacktestRun,
    ModelPrediction,
    PredictionResult,
)
from app.schemas.prediction import (
    BacktestReportOut,
    BacktestRunRequest,
    PredictionGenerateRequest,
    PredictionOut,
)
from app.services.prediction_service import (
    evaluate_pending_predictions,
    generate_asset_prediction,
    get_asset_candles,
)

router = APIRouter(tags=["Predictions, Performance & Backtesting"])


def _to_pred_out(p: ModelPrediction) -> PredictionOut:
    return PredictionOut(
        id=p.id,
        asset_id=p.asset_id,
        symbol=p.asset.symbol if p.asset else "",
        category=p.asset.category.name if p.asset and p.asset.category else "",
        horizon_minutes=p.horizon_minutes,
        direction=p.direction,
        prob_up=p.prob_up,
        prob_down=p.prob_down,
        prob_tie=p.prob_tie,
        calibrated_confidence=p.calibrated_confidence,
        reference_price=p.reference_price,
        model_version=p.model_version.version_tag if p.model_version else "unassigned",
        data_source=p.data_source,
        data_quality=p.data_quality,
        is_mock_data=p.is_mock_data,
        decision_reason=p.decision_reason,
        technical_summary=p.technical_summary or {},
        prediction_timestamp=p.prediction_timestamp,
        expiry_timestamp=p.expiry_timestamp,
        actual_expiry_price=p.result.actual_expiry_price if p.result else None,
        outcome=p.result.outcome if p.result else "PENDING",
    )


@router.post("/predictions/generate", response_model=PredictionOut)
def create_prediction(
    payload: PredictionGenerateRequest,
    algorithm: str = Query("xgboost", pattern="^(xgboost|lightgbm|random_forest|logistic_regression)$"),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    if payload.horizon_minutes not in (1, 2, 5):
        raise HTTPException(status_code=400, detail="Horizon must be 1, 2, or 5 minutes")
    pred = generate_asset_prediction(db, asset, payload.horizon_minutes, algorithm=algorithm)
    return _to_pred_out(pred)


@router.get("/predictions/history", response_model=List[PredictionOut])
def get_prediction_history(
    asset_id: Optional[int] = None,
    horizon: Optional[int] = None,
    outcome: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    evaluate_pending_predictions(db)
    q = db.query(ModelPrediction).outerjoin(PredictionResult)
    if asset_id:
        q = q.filter(ModelPrediction.asset_id == asset_id)
    if horizon:
        q = q.filter(ModelPrediction.horizon_minutes == horizon)
    if outcome:
        q = q.filter(PredictionResult.outcome == outcome.upper())
    rows = q.order_by(ModelPrediction.prediction_timestamp.desc()).limit(limit).all()
    return [_to_pred_out(r) for r in rows]


@router.get("/predictions/{prediction_id}", response_model=PredictionOut)
def get_prediction(prediction_id: int, db: Session = Depends(get_db)):
    p = db.query(ModelPrediction).filter(ModelPrediction.id == prediction_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return _to_pred_out(p)


@router.get("/performance/summary")
def get_performance_summary(db: Session = Depends(get_db)):
    evaluate_pending_predictions(db)
    # Keep live paper-forecast performance strictly separate from backtests & mock-flagged runs
    live_preds = (
        db.query(ModelPrediction)
        .join(PredictionResult)
        .filter(ModelPrediction.is_mock_data.is_(False))
        .all()
    )
    dev_preds = (
        db.query(ModelPrediction)
        .join(PredictionResult)
        .filter(ModelPrediction.is_mock_data.is_(True))
        .all()
    )

    def summarize(rows: List[ModelPrediction]) -> dict:
        evaluated = [r for r in rows if r.result and r.result.outcome in ("CORRECT", "INCORRECT")]
        correct = [r for r in evaluated if r.result.outcome == "CORRECT"]
        up_eval = [r for r in evaluated if r.direction == "UP"]
        dn_eval = [r for r in evaluated if r.direction == "DOWN"]
        return {
            "total_predictions": len(rows),
            "evaluated": len(evaluated),
            "directional_accuracy": round(len(correct) / len(evaluated), 4) if evaluated else 0.0,
            "up_accuracy": round(sum(1 for r in up_eval if r.result.outcome == "CORRECT") / len(up_eval), 4) if up_eval else 0.0,
            "down_accuracy": round(sum(1 for r in dn_eval if r.result.outcome == "CORRECT") / len(dn_eval), 4) if dn_eval else 0.0,
        }

    latest_backtests = db.query(BacktestResult).order_by(BacktestResult.id.desc()).limit(10).all()
    avg_bt_acc = (
        round(sum(b.directional_accuracy for b in latest_backtests) / len(latest_backtests), 4)
        if latest_backtests
        else 0.0
    )

    return {
        "live_paper_performance": summarize(live_preds),
        "dev_mock_paper_performance": summarize(dev_preds),
        "historical_backtest_summary": {
            "runs_completed": len(latest_backtests),
            "avg_directional_accuracy": avg_bt_acc,
        },
        "disclaimer": "Live paper, development mock, and historical backtest metrics are strictly separated.",
    }


@router.get("/performance/assets")
def get_performance_by_asset(db: Session = Depends(get_db)):
    assets = db.query(Asset).filter(Asset.is_active.is_(True)).all()
    out = []
    for a in assets:
        preds = (
            db.query(ModelPrediction)
            .join(PredictionResult)
            .filter(ModelPrediction.asset_id == a.id, PredictionResult.outcome.in_(["CORRECT", "INCORRECT"]))
            .all()
        )
        wins = sum(1 for p in preds if p.result.outcome == "CORRECT")
        out.append(
            {
                "asset_id": a.id,
                "symbol": a.symbol,
                "evaluated": len(preds),
                "accuracy": round(wins / len(preds), 4) if preds else 0.0,
            }
        )
    return out


@router.get("/performance/horizons")
def get_performance_by_horizon(db: Session = Depends(get_db)):
    out = []
    for h in (1, 2, 5):
        preds = (
            db.query(ModelPrediction)
            .join(PredictionResult)
            .filter(ModelPrediction.horizon_minutes == h, PredictionResult.outcome.in_(["CORRECT", "INCORRECT"]))
            .all()
        )
        wins = sum(1 for p in preds if p.result.outcome == "CORRECT")
        out.append(
            {
                "horizon_minutes": h,
                "evaluated": len(preds),
                "accuracy": round(wins / len(preds), 4) if preds else 0.0,
            }
        )
    return out


@router.post("/backtesting/run", response_model=BacktestReportOut)
def run_backtest(payload: BacktestRunRequest, db: Session = Depends(get_db)):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    candles, df, _ = get_asset_candles(asset, timeframe="1m", limit=payload.lookback_candles)
    if df.empty:
        raise HTTPException(status_code=400, detail="Historical data unavailable for this asset")

    is_mock = any(c.is_mock for c in candles)
    category_name = asset.category.name if asset.category else "Forex"

    report = run_walk_forward_backtest(
        df=df,
        horizon_minutes=payload.horizon_minutes,
        algorithm=payload.model_algorithm,
        category=category_name,
        spread=asset.typical_spread,
        payout_ratio=payload.payout_ratio,
        confidence_threshold=payload.confidence_threshold,
    )

    run = BacktestRun(
        asset_id=asset.id,
        horizon_minutes=payload.horizon_minutes,
        start_date=candles[0].timestamp,
        end_date=candles[-1].timestamp,
        status="completed",
        config=payload.model_dump(),
        is_mock_data=is_mock,
    )
    db.add(run)
    db.flush()

    res = BacktestResult(run_id=run.id, **report)
    db.add(res)
    db.commit()

    return BacktestReportOut(
        run_id=run.id,
        asset_symbol=asset.symbol,
        horizon_minutes=payload.horizon_minutes,
        model_algorithm=payload.model_algorithm,
        is_mock_data=is_mock,
        **report,
    )


@router.get("/backtesting/jobs")
def list_backtest_jobs(db: Session = Depends(get_db)):
    runs = db.query(BacktestRun).order_by(BacktestRun.id.desc()).limit(25).all()
    return [
        {
            "run_id": r.id,
            "asset_symbol": r.asset.symbol if r.asset else "",
            "horizon_minutes": r.horizon_minutes,
            "status": r.status,
            "is_mock_data": r.is_mock_data,
            "directional_accuracy": r.result.directional_accuracy if r.result else None,
            "expected_value": r.result.expected_value if r.result else None,
            "created_at": r.created_at,
        }
        for r in runs
    ]


@router.get("/backtesting/reports/{run_id}", response_model=BacktestReportOut)
def get_backtest_report(run_id: int, db: Session = Depends(get_db)):
    run = db.query(BacktestRun).filter(BacktestRun.id == run_id).first()
    if not run or not run.result:
        raise HTTPException(status_code=404, detail="Backtest report not found")
    r = run.result
    return BacktestReportOut(
        run_id=run.id,
        asset_symbol=run.asset.symbol if run.asset else "",
        horizon_minutes=run.horizon_minutes,
        model_algorithm=(run.config or {}).get("model_algorithm", "xgboost"),
        is_mock_data=run.is_mock_data,
        total_signals=r.total_signals,
        trade_signals=r.trade_signals,
        directional_accuracy=r.directional_accuracy,
        up_accuracy=r.up_accuracy,
        down_accuracy=r.down_accuracy,
        brier_score=r.brier_score,
        log_loss=r.log_loss,
        precision=r.precision,
        recall=r.recall,
        expected_value=r.expected_value,
        max_drawdown=r.max_drawdown,
        confusion_matrix=r.confusion_matrix,
        calibration_curve=r.calibration_curve,
        equity_curve=r.equity_curve,
    )
