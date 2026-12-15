"""Reusable, leakage-free feature engineering pipeline for TradeMind AI."""

from typing import Dict, List, Tuple
import numpy as np
import pandas as pd

from app.technical_analysis.indicators import compute_all_indicators

FEATURE_COLUMNS: List[str] = [
    "body_pct",
    "upper_wick_pct",
    "lower_wick_pct",
    "ret_1",
    "ret_2",
    "ret_3",
    "ret_5",
    "dist_ema_9",
    "dist_ema_21",
    "dist_ema_50",
    "dist_ema_200",
    "slope_ema_9",
    "slope_ema_21",
    "rsi_14",
    "macd",
    "macd_signal",
    "macd_hist",
    "bb_width",
    "atr_pct",
    "adx",
    "plus_di",
    "minus_di",
    "stoch_k",
    "stoch_d",
    "stoch_rsi",
    "roc_10",
    "supertrend_dir",
    "hist_vol_20",
    "dist_support",
    "dist_resistance",
    "pattern_bias",
    "hour_sin",
    "hour_cos",
    "category_code",
]

CATEGORY_MAP: Dict[str, float] = {
    "Forex": 1.0,
    "Gold & Silver": 2.0,
    "Cryptocurrency": 3.0,
    "Commodities": 4.0,
}


def build_features(df: pd.DataFrame, category: str = "Forex") -> pd.DataFrame:
    """Compute strictly causal features at each timestamp t using only data <= t."""
    ind = compute_all_indicators(df).copy()
    close = ind["close"].replace(0, np.nan)
    rng = (ind["high"] - ind["low"]).replace(0, np.nan)

    feat = pd.DataFrame(index=ind.index)
    feat["body_pct"] = ((ind["close"] - ind["open"]).abs() / rng).fillna(0.0)
    feat["upper_wick_pct"] = ((ind["high"] - ind[["open", "close"]].max(axis=1)) / rng).fillna(0.0)
    feat["lower_wick_pct"] = ((ind[["open", "close"]].min(axis=1) - ind["low"]) / rng).fillna(0.0)

    feat["ret_1"] = ind["close"].pct_change(1).fillna(0.0)
    feat["ret_2"] = ind["close"].pct_change(2).fillna(0.0)
    feat["ret_3"] = ind["close"].pct_change(3).fillna(0.0)
    feat["ret_5"] = ind["close"].pct_change(5).fillna(0.0)

    feat["dist_ema_9"] = ((ind["close"] - ind["ema_9"]) / close).fillna(0.0)
    feat["dist_ema_21"] = ((ind["close"] - ind["ema_21"]) / close).fillna(0.0)
    feat["dist_ema_50"] = ((ind["close"] - ind["ema_50"]) / close).fillna(0.0)
    feat["dist_ema_200"] = ((ind["close"] - ind["ema_200"]) / close).fillna(0.0)

    feat["slope_ema_9"] = ind["ema_9"].pct_change(3).fillna(0.0)
    feat["slope_ema_21"] = ind["ema_21"].pct_change(5).fillna(0.0)

    feat["rsi_14"] = ind["rsi_14"].fillna(50.0) / 100.0
    feat["macd"] = (ind["macd"] / close).fillna(0.0)
    feat["macd_signal"] = (ind["macd_signal"] / close).fillna(0.0)
    feat["macd_hist"] = (ind["macd_hist"] / close).fillna(0.0)

    feat["bb_width"] = ind["bb_width"].fillna(0.0)
    feat["atr_pct"] = (ind["atr_14"] / close).fillna(0.0)
    feat["adx"] = ind["adx"].fillna(20.0) / 100.0
    feat["plus_di"] = ind["plus_di"].fillna(20.0) / 100.0
    feat["minus_di"] = ind["minus_di"].fillna(20.0) / 100.0
    feat["stoch_k"] = ind["stoch_k"].fillna(50.0) / 100.0
    feat["stoch_d"] = ind["stoch_d"].fillna(50.0) / 100.0
    feat["stoch_rsi"] = ind["stoch_rsi"].fillna(50.0) / 100.0
    feat["roc_10"] = (ind["roc_10"] / 100.0).fillna(0.0)
    feat["supertrend_dir"] = ind["supertrend_dir"].fillna(1.0)
    feat["hist_vol_20"] = ind["hist_vol_20"].fillna(0.0)

    rolling_low = ind["low"].rolling(20, min_periods=1).min()
    rolling_high = ind["high"].rolling(20, min_periods=1).max()
    feat["dist_support"] = ((ind["close"] - rolling_low) / close).fillna(0.0)
    feat["dist_resistance"] = ((rolling_high - ind["close"]) / close).fillna(0.0)

    # Causal candlestick bias (bullish engulfing / pinbar proxy)
    bull_pin = (feat["lower_wick_pct"] > 0.55) & (feat["body_pct"] < 0.35)
    bear_pin = (feat["upper_wick_pct"] > 0.55) & (feat["body_pct"] < 0.35)
    feat["pattern_bias"] = np.where(bull_pin, 1.0, np.where(bear_pin, -1.0, 0.0))

    # Session cyclical encoding
    if "timestamp" in ind.columns:
        ts = pd.to_datetime(ind["timestamp"], utc=True)
        hours = ts.dt.hour + ts.dt.minute / 60.0
    else:
        hours = pd.Series(12.0, index=ind.index)
    feat["hour_sin"] = np.sin(2 * np.pi * hours / 24.0)
    feat["hour_cos"] = np.cos(2 * np.pi * hours / 24.0)
    feat["category_code"] = CATEGORY_MAP.get(category, 0.0)

    return feat[FEATURE_COLUMNS].replace([np.inf, -np.inf], 0.0).fillna(0.0)


def create_horizon_labels(
    df: pd.DataFrame,
    horizon_steps: int,
    spread: float = 0.0,
) -> Tuple[pd.Series, pd.Series]:
    """Create forward directional labels (1=UP, 0=DOWN, -1=TIE) with spread awareness."""
    entry_price = df["close"]
    expiry_price = df["close"].shift(-horizon_steps)
    diff = expiry_price - entry_price

    # Neutral band accounts for spread / micro-ties
    tie_band = max(spread * 0.25, 1e-8)
    labels = pd.Series(-1, index=df.index, dtype=int)
    labels = labels.where(diff.abs() <= tie_band, np.where(diff > 0, 1, 0))
    valid_mask = expiry_price.notna() & (labels != -1)
    return labels, valid_mask
