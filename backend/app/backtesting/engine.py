"""Walk-Forward Historical Backtesting Engine.

Strictly chronological evaluation with purging/embargo, spread modeling,
explicit payout assumptions, calibration curve, and equity drawdown.
"""

from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, log_loss, precision_score, recall_score

from ml.features.pipeline import FEATURE_COLUMNS, build_features, create_horizon_labels
from ml.training.trainer import _build_estimator


def run_walk_forward_backtest(
    df: pd.DataFrame,
    horizon_minutes: int = 1,
    algorithm: str = "xgboost",
    category: str = "Forex",
    spread: float = 0.0001,
    payout_ratio: float = 0.82,
    confidence_threshold: float = 0.56,
) -> Dict[str, Any]:
    """Execute chronological walk-forward validation without future data leakage."""
    if len(df) < 180:
        raise ValueError("At least 180 historical candles are required for walk-forward backtesting")

    features = build_features(df, category=category)
    labels, valid_mask = create_horizon_labels(df, horizon_steps=horizon_minutes, spread=spread)

    warmup = 30
    mask = valid_mask.iloc[warmup:]
    X = features.iloc[warmup:][mask].reset_index(drop=True)
    y = labels.iloc[warmup:][mask].reset_index(drop=True)
    close_prices = df["close"].iloc[warmup:][mask].reset_index(drop=True)
    timestamps = df["timestamp"].iloc[warmup:][mask].reset_index(drop=True)

    n = len(X)
    if n < 120:
        raise ValueError("Insufficient valid non-tie bars for walk-forward backtesting")

    embargo = max(horizon_minutes, 2)
    initial_train = int(n * 0.55)
    step_size = max(25, (n - initial_train) // 4)

    all_probs: List[float] = []
    all_targets: List[int] = []
    all_ts: List[str] = []

    cursor = initial_train
    while cursor + embargo < n:
        train_end = cursor
        test_start = cursor + embargo
        test_end = min(n, test_start + step_size)
        if test_start >= test_end:
            break

        X_tr, y_tr = X.iloc[:train_end], y.iloc[:train_end]
        X_te, y_te = X.iloc[test_start:test_end], y.iloc[test_start:test_end]

        if y_tr.nunique() < 2:
            cursor += step_size
            continue

        model = _build_estimator(algorithm)
        model.fit(X_tr[FEATURE_COLUMNS], y_tr)
        probs = model.predict_proba(X_te[FEATURE_COLUMNS])[:, 1]

        all_probs.extend(probs.tolist())
        all_targets.extend(y_te.tolist())
        all_ts.extend([str(t) for t in timestamps.iloc[test_start:test_end].tolist()])
        cursor += step_size

    if not all_probs:
        raise ValueError("Walk-forward backtest produced zero out-of-sample predictions")

    probs_arr = np.array(all_probs)
    targets_arr = np.array(all_targets)
    preds_arr = (probs_arr >= 0.5).astype(int)

    # Confidence-gated signals
    conf_arr = np.maximum(probs_arr, 1.0 - probs_arr)
    trade_mask = conf_arr >= confidence_threshold

    total_signals = len(targets_arr)
    trade_signals = int(trade_mask.sum())

    if trade_signals > 0:
        t_targets = targets_arr[trade_mask]
        t_preds = preds_arr[trade_mask]
        directional_acc = float((t_targets == t_preds).mean())
        up_mask = t_preds == 1
        dn_mask = t_preds == 0
        up_acc = float((t_targets[up_mask] == 1).mean()) if up_mask.any() else 0.0
        down_acc = float((t_targets[dn_mask] == 0).mean()) if dn_mask.any() else 0.0
    else:
        directional_acc = float((targets_arr == preds_arr).mean())
        up_acc = 0.0
        down_acc = 0.0

    brier = float(brier_score_loss(targets_arr, probs_arr))
    ll = float(log_loss(targets_arr, np.clip(probs_arr, 1e-6, 1 - 1e-6), labels=[0, 1]))
    prec = float(precision_score(targets_arr, preds_arr, zero_division=0))
    rec = float(recall_score(targets_arr, preds_arr, zero_division=0))

    tp = int(((preds_arr == 1) & (targets_arr == 1)).sum())
    tn = int(((preds_arr == 0) & (targets_arr == 0)).sum())
    fp = int(((preds_arr == 1) & (targets_arr == 0)).sum())
    fn = int(((preds_arr == 0) & (targets_arr == 1)).sum())

    # Calibration curve
    n_bins = min(5, max(2, len(targets_arr) // 10))
    prob_true, prob_pred = calibration_curve(targets_arr, probs_arr, n_bins=n_bins, strategy="uniform")
    cal_curve = [
        {"bin_prob": round(float(p), 4), "actual_freq": round(float(t), 4)}
        for t, p in zip(prob_true, prob_pred)
    ]

    # Simulated paper-trading equity curve (unit stake = 1.0, win = +payout_ratio, loss = -1.0)
    equity = 100.0
    peak = 100.0
    max_dd = 0.0
    equity_curve: List[Dict[str, Any]] = []
    wins = 0
    losses = 0

    for i in range(total_signals):
        if trade_mask[i]:
            if preds_arr[i] == targets_arr[i]:
                equity += payout_ratio
                wins += 1
            else:
                equity -= 1.0
                losses += 1
            peak = max(peak, equity)
            dd = (peak - equity) / peak if peak > 0 else 0.0
            max_dd = max(max_dd, dd)
        equity_curve.append({"step": i + 1, "timestamp": all_ts[i], "equity": round(equity, 2)})

    ev = (directional_acc * payout_ratio) - ((1.0 - directional_acc) * 1.0) if trade_signals > 0 else 0.0

    return {
        "total_signals": total_signals,
        "trade_signals": trade_signals,
        "directional_accuracy": round(directional_acc, 4),
        "up_accuracy": round(up_acc, 4),
        "down_accuracy": round(down_acc, 4),
        "brier_score": round(brier, 4),
        "log_loss": round(ll, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "expected_value": round(ev, 4),
        "max_drawdown": round(max_dd, 4),
        "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        "calibration_curve": cal_curve,
        "equity_curve": equity_curve[-100:],
    }
