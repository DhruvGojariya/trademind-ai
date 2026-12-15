"""Model inference wrapper for calibrated 1m, 2m, and 5m directional forecasting."""

from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import pandas as pd

from ml.features.pipeline import FEATURE_COLUMNS, build_features
from ml.training.trainer import train_and_evaluate_model


class ModelPredictor:
    """Loads serialized joblib models and produces calibrated directional probabilities."""

    def __init__(self, models_dir: str) -> None:
        self.models_dir = Path(models_dir)
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _artifact_path(self, algorithm: str, horizon_minutes: int) -> Path:
        return self.models_dir / f"{algorithm}_h{horizon_minutes}.joblib"

    def load_or_train(
        self,
        df: pd.DataFrame,
        horizon_minutes: int,
        algorithm: str = "xgboost",
        category: str = "Forex",
        spread: float = 0.0001,
    ) -> Dict[str, Any]:
        key = f"{algorithm}_h{horizon_minutes}"
        if key in self._cache:
            return self._cache[key]

        path = self._artifact_path(algorithm, horizon_minutes)
        if path.exists():
            bundle = joblib.load(path)
            self._cache[key] = bundle
            return bundle

        # Train initial baseline artifact from historical data if not yet serialized
        result = train_and_evaluate_model(
            df=df,
            horizon_minutes=horizon_minutes,
            algorithm=algorithm,
            category=category,
            spread=spread,
            models_dir=str(self.models_dir),
        )
        bundle = joblib.load(self._artifact_path(algorithm, horizon_minutes))
        bundle["validation_metrics"] = result["metrics"]
        self._cache[key] = bundle
        return bundle

    def predict_latest(
        self,
        df: pd.DataFrame,
        horizon_minutes: int,
        algorithm: str = "xgboost",
        category: str = "Forex",
        spread: float = 0.0001,
    ) -> Dict[str, Any]:
        bundle = self.load_or_train(df, horizon_minutes, algorithm, category, spread)
        features = build_features(df, category=category)
        latest_x = features[FEATURE_COLUMNS].iloc[[-1]]
        model = bundle["model"]

        probs = model.predict_proba(latest_x)[0]
        prob_down = float(probs[0])
        prob_up = float(probs[1])
        tie_rate = float(bundle.get("tie_rate", 0.0))

        # Adjust for historical tie probability while keeping UP + DOWN + TIE = 1.0
        scale = max(0.0, 1.0 - tie_rate)
        adj_up = round(prob_up * scale, 4)
        adj_down = round(prob_down * scale, 4)
        adj_tie = round(max(0.0, 1.0 - adj_up - adj_down), 4)

        raw_dir = "UP" if adj_up >= adj_down else "DOWN"
        calibrated_conf = round(max(adj_up, adj_down), 4)

        return {
            "prob_up": adj_up,
            "prob_down": adj_down,
            "prob_tie": adj_tie,
            "raw_direction": raw_dir,
            "calibrated_confidence": calibrated_conf,
            "model_version": bundle.get("version_tag", f"{algorithm}_h{horizon_minutes}_v1"),
            "algorithm": algorithm,
            "validation_metrics": bundle.get("validation_metrics", {}),
        }
