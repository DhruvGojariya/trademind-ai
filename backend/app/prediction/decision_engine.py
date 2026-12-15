"""Prediction Decision & Risk Engine.

Evaluates data quality, feed freshness, volatility, and calibrated confidence
to return UP, DOWN, or NO_TRADE. Never forces a prediction.
"""

from dataclasses import dataclass
from typing import Dict

from app.core.config import settings


@dataclass
class DecisionOutcome:
    direction: str  # UP, DOWN, NO_TRADE
    reason: str


class DecisionEngine:
    def __init__(
        self,
        min_confidence: float = settings.MIN_CONFIDENCE_THRESHOLD,
        max_volatility: float = settings.MAX_VOLATILITY_THRESHOLD,
    ) -> None:
        self.min_confidence = min_confidence
        self.max_volatility = max_volatility

    def evaluate(
        self,
        *,
        is_fresh: bool,
        freshness_message: str,
        candle_count: int,
        forecasting_enabled: bool,
        is_otc: bool,
        has_authorized_provider: bool,
        ml_result: Dict,
        atr_pct: float,
    ) -> DecisionOutcome:
        if not forecasting_enabled:
            return DecisionOutcome("NO_TRADE", "Forecasting disabled for this asset")
        if is_otc and not has_authorized_provider:
            return DecisionOutcome("NO_TRADE", "No authorized OTC data provider available")
        if not has_authorized_provider:
            return DecisionOutcome("NO_TRADE", "No reliable data provider available")
        if not is_fresh:
            return DecisionOutcome("NO_TRADE", f"Data quality check failed: {freshness_message}")
        if candle_count < 120:
            return DecisionOutcome("NO_TRADE", f"Insufficient historical candles ({candle_count} < 120)")
        if atr_pct > self.max_volatility:
            return DecisionOutcome("NO_TRADE", f"Excessive volatility regime (ATR%={atr_pct:.4f})")

        conf = float(ml_result.get("calibrated_confidence", 0.0))
        raw_dir = ml_result.get("raw_direction", "NO_TRADE")
        if conf < self.min_confidence:
            return DecisionOutcome(
                "NO_TRADE",
                f"Calibrated probability ({conf:.2%}) below threshold ({self.min_confidence:.2%})",
            )

        return DecisionOutcome(
            raw_dir,
            f"Passed quality, volatility, and calibration gates (conf={conf:.2%})",
        )


decision_engine = DecisionEngine()
