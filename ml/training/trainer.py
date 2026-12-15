"""Chronological ML training pipeline with purging, calibration, and serialization."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import GradientBoostingClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.features.pipeline import FEATURE_COLUMNS, build_features, create_horizon_labels


class CalibratedWrapper:
    """Framework-agnostic probability calibrator (Platt sigmoid or isotonic) compatible with XGBoost/LightGBM/sklearn."""

    def __init__(self, base_model: Any, method: str = "sigmoid") -> None:
        self.base_model = base_model
        self.method = method
        self.calibrator: Any = None

    def fit_calibrator(self, X_cal: pd.DataFrame, y_cal: pd.Series) -> "CalibratedWrapper":
        raw_probs = np.clip(self.base_model.predict_proba(X_cal)[:, 1], 1e-6, 1 - 1e-6)
        if self.method == "isotonic":
            iso = IsotonicRegression(out_of_bounds="clip")
            iso.fit(raw_probs, y_cal.values)
            self.calibrator = iso
        else:
            logits = np.log(raw_probs / (1.0 - raw_probs)).reshape(-1, 1)
            lr = LogisticRegression(C=1.0, max_iter=500)
            lr.fit(logits, y_cal.values)
            self.calibrator = lr
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        raw = self.base_model.predict_proba(X)
        if self.calibrator is None:
            return raw
        p1 = np.clip(raw[:, 1], 1e-6, 1 - 1e-6)
        if self.method == "isotonic":
            cal_p1 = np.clip(self.calibrator.predict(p1), 1e-6, 1 - 1e-6)
        else:
            logits = np.log(p1 / (1.0 - p1)).reshape(-1, 1)
            cal_p1 = np.clip(self.calibrator.predict_proba(logits)[:, 1], 1e-6, 1 - 1e-6)
        return np.column_stack([1.0 - cal_p1, cal_p1])


def _build_estimator(algorithm: str):
    if algorithm == "logistic_regression":
        return Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, C=0.5))])
    if algorithm == "random_forest":
        return RandomForestClassifier(n_estimators=120, max_depth=6, min_samples_leaf=8, random_state=42)
    if algorithm == "xgboost":
        try:
            from xgboost import XGBClassifier

            return XGBClassifier(
                n_estimators=120,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.85,
                colsample_bytree=0.85,
                eval_metric="logloss",
                random_state=42,
            )
        except Exception:
            return GradientBoostingClassifier(n_estimators=120, max_depth=4, learning_rate=0.05, random_state=42)
    if algorithm == "lightgbm":
        try:
            from lightgbm import LGBMClassifier

            return LGBMClassifier(
                n_estimators=120,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.85,
                colsample_bytree=0.85,
                random_state=42,
                verbose=-1,
            )
        except Exception:
            return HistGradientBoostingClassifier(max_iter=120, max_depth=4, learning_rate=0.05, random_state=42)
    raise ValueError(f"Unsupported algorithm: {algorithm}")


def train_and_evaluate_model(
    df: pd.DataFrame,
    horizon_minutes: int,
    algorithm: str = "xgboost",
    category: str = "Forex",
    spread: float = 0.0001,
    calibration_method: str = "sigmoid",
    models_dir: Optional[str] = None,
    version_tag: Optional[str] = None,
) -> Dict[str, Any]:
    """Train a calibrated directional classifier using strict chronological split + embargo."""
    if len(df) < 120:
        raise ValueError("At least 120 candles required for chronological training and validation")

    features = build_features(df, category=category)
    labels, valid_mask = create_horizon_labels(df, horizon_steps=horizon_minutes, spread=spread)

    warmup = 30
    idx_valid = valid_mask.iloc[warmup:]
    X = features.iloc[warmup:][idx_valid].reset_index(drop=True)
    y = labels.iloc[warmup:][idx_valid].reset_index(drop=True)

    if len(X) < 80 or y.nunique() < 2:
        raise ValueError("Insufficient non-tie samples or single-class target for training")

    embargo = max(horizon_minutes, 2)
    n = len(X)
    train_end = int(n * 0.65)
    cal_start = train_end + embargo
    cal_end = int(n * 0.80)
    test_start = cal_end + embargo

    if test_start >= n - 10 or cal_start >= cal_end - 10:
        raise ValueError("Dataset too small after applying chronological embargo")

    X_train, y_train = X.iloc[:train_end], y.iloc[:train_end]
    X_cal, y_cal = X.iloc[cal_start:cal_end], y.iloc[cal_start:cal_end]
    X_test, y_test = X.iloc[test_start:], y.iloc[test_start:]

    base_model = _build_estimator(algorithm)
    base_model.fit(X_train, y_train)

    if y_cal.nunique() == 2 and len(X_cal) >= 20:
        model_to_save: Any = CalibratedWrapper(base_model, method=calibration_method).fit_calibrator(X_cal, y_cal)
    else:
        model_to_save = base_model

    probs = model_to_save.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)

    acc = float(accuracy_score(y_test, preds))
    brier = float(brier_score_loss(y_test, probs))
    ll = float(log_loss(y_test, np.clip(probs, 1e-6, 1 - 1e-6), labels=[0, 1]))
    prec = float(precision_score(y_test, preds, zero_division=0))
    rec = float(recall_score(y_test, preds, zero_division=0))

    prob_true, prob_pred = calibration_curve(y_test, probs, n_bins=min(5, len(y_test)), strategy="uniform")
    cal_curve = [
        {"mean_predicted_prob": round(float(p), 4), "fraction_of_positives": round(float(t), 4)}
        for t, p in zip(prob_true, prob_pred)
    ]

    tie_rate = float(1.0 - valid_mask.iloc[warmup:-horizon_minutes].mean())
    tag = version_tag or f"{algorithm}_h{horizon_minutes}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    artifact_path = ""
    if models_dir:
        out_dir = Path(models_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        artifact_file = out_dir / f"{algorithm}_h{horizon_minutes}.joblib"
        joblib.dump(
            {
                "model": model_to_save,
                "algorithm": algorithm,
                "horizon_minutes": horizon_minutes,
                "feature_columns": FEATURE_COLUMNS,
                "version_tag": tag,
                "tie_rate": round(tie_rate, 4),
                "trained_at": datetime.now(timezone.utc).isoformat(),
            },
            artifact_file,
        )
        artifact_path = str(artifact_file)

    return {
        "algorithm": algorithm,
        "horizon_minutes": horizon_minutes,
        "version_tag": tag,
        "artifact_path": artifact_path,
        "calibration_method": calibration_method,
        "train_samples": len(X_train),
        "calibration_samples": len(X_cal),
        "test_samples": len(X_test),
        "metrics": {
            "out_of_sample_accuracy": round(acc, 4),
            "brier_score": round(brier, 4),
            "log_loss": round(ll, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "tie_rate": round(tie_rate, 4),
            "calibration_curve": cal_curve,
        },
        "model_object": model_to_save,
    }
