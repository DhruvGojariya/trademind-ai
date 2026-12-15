# ML Training & Walk-Forward Backtesting Guide

## Feature Engineering (`ml/features/pipeline.py`)
All 34 features are computed strictly causally at timestamp `t` using only candles `<= t`:
- Candle geometry (`body_pct`, `upper_wick_pct`, `lower_wick_pct`)
- Lagged returns (`ret_1`, `ret_2`, `ret_3`, `ret_5`)
- EMA distances & slopes (`EMA 9, 21, 50, 200`)
- Momentum (`RSI 14`, `MACD`, `Stochastic`, `StochRSI`, `ROC 10`)
- Volatility & Trend (`ATR%`, `Bollinger Band Width`, `ADX`, `Supertrend`, `Historical Volatility`)
- Support/Resistance distances & cyclical session time

## Chronological Training & Calibration (`ml/training/trainer.py`)
1. Warmup bars (first 30) and trailing bars without expiry labels are dropped.
2. Data is split chronologically: **65% Train -> Embargo -> 15% Calibration -> Embargo -> 20% Out-of-Sample Test**.
3. `CalibratedClassifierCV` (Platt `sigmoid` or `isotonic`) calibrates probabilities.
4. Separate models are maintained for `1m`, `2m`, and `5m` horizons.

## Walk-Forward Backtesting (`backend/app/backtesting/engine.py`)
- Expanding-window chronological evaluation with `horizon_minutes` embargo.
- Computes Directional Accuracy, UP/DOWN Accuracy, Brier Score, Log Loss, Precision, Recall, Confusion Matrix, Calibration Curve, Expected Value, and Max Simulated Drawdown.
