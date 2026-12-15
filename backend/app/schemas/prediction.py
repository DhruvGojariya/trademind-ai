"""Prediction, backtesting, and performance analytics schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PredictionGenerateRequest(BaseModel):
    asset_id: int
    horizon_minutes: int = Field(..., pattern="^(1|2|5)$") if False else Field(..., ge=1, le=5)


class PredictionOut(BaseModel):
    id: int
    asset_id: int
    symbol: str
    category: str
    horizon_minutes: int
    direction: str  # UP, DOWN, NO_TRADE
    prob_up: float
    prob_down: float
    prob_tie: float
    calibrated_confidence: float
    reference_price: float
    model_version: str
    data_source: str
    data_quality: str
    is_mock_data: bool
    decision_reason: str
    technical_summary: Dict[str, Any]
    prediction_timestamp: datetime
    expiry_timestamp: datetime
    actual_expiry_price: Optional[float] = None
    outcome: str = "PENDING"


class BacktestRunRequest(BaseModel):
    asset_id: int
    horizon_minutes: int = Field(1, ge=1, le=5)
    model_algorithm: str = "xgboost"
    payout_ratio: float = Field(0.82, ge=0.5, le=1.0)
    confidence_threshold: float = Field(0.56, ge=0.5, le=0.95)
    lookback_candles: int = Field(500, ge=150, le=5000)


class BacktestReportOut(BaseModel):
    run_id: int
    asset_symbol: str
    horizon_minutes: int
    model_algorithm: str
    is_mock_data: bool
    total_signals: int
    trade_signals: int
    directional_accuracy: float
    up_accuracy: float
    down_accuracy: float
    brier_score: float
    log_loss: float
    precision: float
    recall: float
    expected_value: float
    max_drawdown: float
    confusion_matrix: Dict[str, int]
    calibration_curve: List[Dict[str, Any]]
    equity_curve: List[Dict[str, Any]]
    disclaimer: str = "Historical backtest results are not a guarantee of future performance."
